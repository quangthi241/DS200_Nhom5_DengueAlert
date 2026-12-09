"""Tải file qua HTTP có resume (Range), kiểm tra kích thước theo Content-Length, ghi .part rồi đổi tên."""
from __future__ import annotations

import time
from pathlib import Path

import requests

UA = {"User-Agent": "denguealert-student-project/1.0"}


def remote_size(url: str, timeout: int = 60) -> int | None:
    r = requests.head(url, headers=UA, timeout=timeout, allow_redirects=True)
    if r.status_code != 200:
        return None
    n = r.headers.get("Content-Length")
    return int(n) if n else None


def download(url: str, dest: Path, retries: int = 5, chunk: int = 1 << 20, timeout: int = 120) -> Path:
    """Bỏ qua nếu file đích đã đủ kích thước; tiếp tục từ .part nếu bị ngắt."""
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    size = remote_size(url)
    if dest.exists() and (size is None or dest.stat().st_size == size):
        print(f"  đã có {dest.name}")
        return dest
    part = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(1, retries + 1):
        have = part.stat().st_size if part.exists() else 0
        hdr = dict(UA, **({"Range": f"bytes={have}-"} if have else {}))
        try:
            with requests.get(url, headers=hdr, stream=True, timeout=timeout) as r:
                if r.status_code == 200 and have:          # máy chủ không hỗ trợ Range
                    have = 0
                    part.unlink(missing_ok=True)
                r.raise_for_status()
                with open(part, "ab" if have else "wb") as f:
                    for b in r.iter_content(chunk):
                        f.write(b)
            if size is not None and part.stat().st_size != size:
                raise IOError(f"kích thước sai {part.stat().st_size} != {size}")
            part.rename(dest)
            print(f"  tải xong {dest.name} ({dest.stat().st_size / 1e6:.1f} MB)")
            return dest
        except (requests.RequestException, IOError) as e:
            print(f"  lỗi lần {attempt}: {e}; thử lại sau {5 * attempt}s")
            time.sleep(5 * attempt)
    raise RuntimeError(f"không tải được {url}")
