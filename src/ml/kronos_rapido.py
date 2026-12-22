"""Generador rápido para Kronos (se ejecuta con el entorno .venv-kronos).

El código oficial vuelve a procesar las 488 velas de contexto en cada paso y para cada futuro.
Aquí se procesan UNA vez y se guardan sus claves y valores de atención (KV cache). El resultado
es el mismo (tests/kronos_igual_que_oficial.py); solo cambia el tiempo.

Válido mientras contexto + horizonte <= 512, que es cuando el oficial no recorta la ventana.
"""
import math
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

RAIZ = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(RAIZ / "externo" / "Kronos"))
from model import Kronos, KronosTokenizer  # noqa: E402
from model.kronos import calc_time_stamps, sample_from_logits  # noqa: E402,F401


def cargar():
    m = RAIZ / "externo" / "modelos"
    return (KronosTokenizer.from_pretrained(str(m / "Kronos-Tokenizer-base")).eval(),
            Kronos.from_pretrained(str(m / "Kronos-small")).eval())


def _girar(att, x, pos0):
    """Codificación rotatoria de posición, igual que la oficial pero empezando en pos0."""
    f = torch.einsum("i,j->ij", torch.arange(pos0, pos0 + x.shape[-2]).type_as(att.rotary.inv_freq), att.rotary.inv_freq)
    e = torch.cat((f, f), -1)
    return x * e.cos() + att.rotary._rotate_half(x) * e.sin()


def _partir(att, capa, x):
    n, m, _ = x.shape
    return capa(x).view(n, m, att.n_heads, att.head_dim).transpose(1, 2)


def _mirar(q, kc, vc, kn, vn, causal):
    """Atención sobre el contexto (compartido por todos los futuros) y lo generado (propio de cada uno)."""
    d, L = q.shape[-1], kc.shape[1]
    propias = q @ kn.transpose(-1, -2)
    if causal and q.shape[2] > 1:
        m = q.shape[2]
        propias = propias.masked_fill(torch.ones(m, m, dtype=torch.bool).triu(1), -math.inf)
    w = torch.softmax(torch.cat([torch.einsum("nhqd,hld->nhql", q, kc), propias], -1) / math.sqrt(d), -1)
    return torch.einsum("nhql,hld->nhqd", w[..., :L], vc) + w[..., L:] @ vn


class Pila:
    """Una pila de bloques del transformador con memoria de lo ya procesado."""

    def __init__(self, bloques):
        self.bloques, self.ctx, self.nuevo, self.largo = bloques, [], [], 0

    def contexto(self, x):
        for b in self.bloques:
            a, y = b.self_attn, b.norm1(x)
            q, k, v = (_partir(a, c, y) for c in (a.q_proj, a.k_proj, a.v_proj))
            q, k = _girar(a, q, 0), _girar(a, k, 0)
            o = F.scaled_dot_product_attention(q, k, v, is_causal=True)
            x = x + a.out_proj(o.transpose(1, 2).reshape(y.shape))
            x = x + b.ffn(b.norm2(x))
            self.ctx.append((k[0], v[0]))
            self.nuevo.append(None)
        self.largo = x.shape[1]
        return x

    def avanzar(self, x):
        for i, b in enumerate(self.bloques):
            a, y = b.self_attn, b.norm1(x)
            q, k, v = (_partir(a, c, y) for c in (a.q_proj, a.k_proj, a.v_proj))
            q, k = _girar(a, q, self.largo), _girar(a, k, self.largo)
            if self.nuevo[i] is not None:
                k, v = torch.cat([self.nuevo[i][0], k], 2), torch.cat([self.nuevo[i][1], v], 2)
            self.nuevo[i] = (k, v)
            o = _mirar(q, *self.ctx[i], k, v, causal=True)
            x = x + a.out_proj(o.transpose(1, 2).reshape(y.shape))
            x = x + b.ffn(b.norm2(x))
        self.largo += x.shape[1]
        return x


@torch.inference_mode()
def generar(tok, mod, x, sello_x, sello_y, n, T=0.9, top_p=0.9):
    """x: contexto (L, 6) sin normalizar: open, high, low, close, volume, amount. Devuelve (n, H, 6)."""
    media, desv = x.mean(0), x.std(0)
    z = torch.from_numpy(np.clip((x - media) / (desv + 1e-5), -5, 5).astype(np.float32))[None]
    sx, sy = (torch.from_numpy(np.asarray(s, dtype=np.float32))[None] for s in (sello_x, sello_y))
    L, H = z.shape[1], sy.shape[1]
    assert L + H <= 512
    c1, c2 = tok.encode(z, half=True)

    pila, dep = Pila(mod.transformer), mod.dep_layer
    h = mod.norm(pila.contexto(mod.embedding([c1, c2]) + mod.time_emb(sx)))
    ca = dep.cross_attn
    kc, vc = _partir(ca, ca.k_proj, h)[0], _partir(ca, ca.v_proj, h)[0]
    ult = h[:, -1:].expand(n, -1, -1)
    kn = vn = torch.empty(n, ca.n_heads, 0, ca.head_dim)
    g1, g2 = [], []
    for i in range(H):
        s1 = sample_from_logits(mod.head(ult)[:, -1], temperature=T, top_k=0, top_p=top_p)
        q = _partir(ca, ca.q_proj, mod.embedding.emb_s1(s1))
        o = ca.out_proj(_mirar(q, kc, vc, kn, vn, causal=False).transpose(1, 2).reshape(n, 1, -1))
        s2 = sample_from_logits(mod.head.cond_forward(dep.norm(ult + o))[:, -1], temperature=T, top_k=0, top_p=top_p)
        g1.append(s1)
        g2.append(s2)
        if i < H - 1:
            ult = mod.norm(pila.avanzar(mod.embedding([s1, s2]) + mod.time_emb(sy[:, i:i + 1])))
            kn, vn = (torch.cat([p, _partir(ca, c, ult)], 2) for p, c in ((kn, ca.k_proj), (vn, ca.v_proj)))
    # De códigos a velas: el decodificador también es causal, así que se usa el mismo truco
    dec = Pila(tok.decoder)
    dec.contexto(tok.post_quant_embed(tok.indices_to_bits([c1, c2], True)))
    y = tok.head(dec.avanzar(tok.post_quant_embed(tok.indices_to_bits([torch.cat(g1, 1), torch.cat(g2, 1)], True))))
    return y.numpy() * (desv + 1e-5) + media
