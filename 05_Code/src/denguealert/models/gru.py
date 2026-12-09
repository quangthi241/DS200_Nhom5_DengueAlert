"""M2 — GRU 12 tháng (TÙY CHỌN, spec §6). Điểm mở rộng cho nhóm.

Giao diện cố định để ``experiments/run_e2.py --with-gru`` gọi được:

    fit_predict_gru(train, val, rows_list, cols, seed) -> list[np.ndarray]

Mặc định hiện tại (chạy được, không cần torch): nếu torch chưa cài thì ném ImportError có hướng
dẫn; nếu có torch thì huấn luyện một GRU nhỏ trên chuỗi 12 gốc gần nhất của mỗi (unit, horizon).
Việc nhóm cần làm: tinh chỉnh kiến trúc/epoch trên Colab GPU, chỉ chọn theo val (spec §5).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SEQ_LEN = 12


def _sequences(df: pd.DataFrame, cols: list[str], stats: tuple) -> tuple[np.ndarray, np.ndarray]:
    mu, sd = stats
    X = ((df[cols] - mu) / sd).fillna(0.0).to_numpy(np.float32)
    seqs = np.zeros((len(df), SEQ_LEN, len(cols)), np.float32)
    pos = 0
    for _, g in df.groupby("unit_id", sort=False):
        idx = np.arange(pos, pos + len(g))
        for j, i in enumerate(idx):
            lo = max(0, j - SEQ_LEN + 1)
            s = X[idx[lo:j + 1]]
            seqs[i, SEQ_LEN - len(s):] = s
        pos += len(g)
    return seqs, df["y"].fillna(0).to_numpy(np.float32)


def fit_predict_gru(train, val, rows_list, cols, seed=0, epochs=20, hidden=32, lr=1e-3):
    try:
        import torch
        from torch import nn
    except ImportError as e:  # pragma: no cover
        raise ImportError("M2 cần PyTorch: pip install '.[gru]' (nên chạy trên Colab GPU)") from e
    torch.manual_seed(seed)
    sort = lambda d: d.sort_values(["unit_id", "origin"]).reset_index()
    train, val = sort(train), sort(val)
    stats = (train[cols].mean(), train[cols].std().replace(0, 1))
    Xtr, ytr = _sequences(train, cols, stats)
    Xva, yva = _sequences(val, cols, stats)

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.gru = nn.GRU(len(cols), hidden, batch_first=True)
            self.head = nn.Linear(hidden, 1)

        def forward(self, x):
            return self.head(self.gru(x)[0][:, -1]).squeeze(-1)

    net, lossf = Net(), nn.BCEWithLogitsLoss()
    opt = torch.optim.Adam(net.parameters(), lr=lr)
    best, best_state = np.inf, None
    for _ in range(epochs):
        net.train()
        perm = torch.randperm(len(Xtr))
        for b in range(0, len(Xtr), 256):
            i = perm[b:b + 256]
            opt.zero_grad()
            loss = lossf(net(torch.from_numpy(Xtr[i])), torch.from_numpy(ytr[i]))
            loss.backward(); opt.step()
        net.eval()
        with torch.no_grad():
            vl = lossf(net(torch.from_numpy(Xva)), torch.from_numpy(yva)).item()
        if vl < best:
            best, best_state = vl, {k: v.clone() for k, v in net.state_dict().items()}
    net.load_state_dict(best_state)
    outs = []
    for r in rows_list:
        rs = sort(r)
        X, _ = _sequences(rs.assign(y=0.0), cols, stats)
        with torch.no_grad():
            p = torch.sigmoid(net(torch.from_numpy(X))).numpy()
        outs.append(pd.Series(p, index=rs["index"]).reindex(r.index).to_numpy())
    return outs
