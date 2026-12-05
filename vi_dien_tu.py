"""Nghiệp vụ lịch sử giao dịch ví ZaloPay của một người dùng.

Mỗi giao dịch là một list: [mã giao dịch, loại "NAP" hoặc "CHI", số tiền (đồng)]. Lịch sử xếp theo thời gian.
Số dư = tổng NAP - tổng CHI. Có hai cách cài: ĐỆ QUY (theo chỉ số, không cắt list) và VÒNG LẶP.
"""
import timeit

RECURSION_SAFE = 500
SAMPLE_TXS = [
    ["ZP001", "NAP", 500000], ["ZP002", "CHI", 45000], ["ZP003", "CHI", 120000],
    ["ZP004", "NAP", 200000], ["ZP005", "CHI", 89000], ["ZP006", "CHI", 35000],
]


def make_txs():
    """Có sẵn. Trả về bản sao lịch sử mẫu."""
    return [t[:] for t in SAMPLE_TXS]


def make_big_txs(n):
    """Có sẵn. Lịch sử giả lập n giao dịch."""
    return [[f"ZP{k}", "NAP" if k % 3 == 0 else "CHI", 1000 + k % 9 * 1000] for k in range(n)]


def money(amount):
    """Có sẵn. 411000 -> "411.000đ"."""
    return f"{amount:,}".replace(",", ".") + "đ"


def net_rec(txs, i=0):
    """Số dư của txs[i:]. Đệ quy theo chỉ số i (không cắt list), không vòng lặp."""
    if i >= len(txs):
        return 0

    code, kind, amount = txs[i]
    if kind == "NAP":
        current = amount
    else:
        current = -amount
    return current + net_rec(txs, i + 1)


def net_loop(txs):
    """Số dư, viết bằng vòng lặp."""
    total = 0
    for tx in txs:
        if tx[1] == "NAP":
            total += tx[2]
        else:
            total -= tx[2]
    return total


def balance(txs):
    """Trả về bộ (số dư, cách tính): chọn đệ quy tối đa 500 giao dịch."""
    if len(txs) <= RECURSION_SAFE:
        return net_rec(txs), "đệ quy"
    return net_loop(txs), "vòng lặp"


def largest_spend(txs, i=0):
    """Khoản CHI lớn nhất trong txs[i:] hoặc None; bằng nhau lấy khoản đứng trước."""
    if i >= len(txs):
        return None

    current = txs[i] if txs[i][1] == "CHI" else None
    later = largest_spend(txs, i + 1)

    if current is None:
        return later
    if later is None:
        return current
    if current[2] >= later[2]:
        return current
    return later


def add_tx(txs, kind_text, amount_text):
    """Ghi giao dịch vào cuối lịch sử, mã "ZP" + số thứ tự 3 chữ số; trả về giao dịch. Lỗi (lịch sử giữ nguyên):
    "Loại phải là NAP hoặc CHI", "Số tiền phải là số nguyên dương", "Số dư không đủ: còn <tiền>"."""
    kind = str(kind_text).strip().upper()
    if kind not in ("NAP", "CHI"):
        raise ValueError("Loại phải là NAP hoặc CHI")

    try:
        amount = int(str(amount_text).strip())
    except (TypeError, ValueError):
        raise ValueError("Số tiền phải là số nguyên dương")

    if amount <= 0:
        raise ValueError("Số tiền phải là số nguyên dương")

    current_balance = net_loop(txs)
    if kind == "CHI" and amount > current_balance:
        raise ValueError("Số dư không đủ: còn " + money(current_balance))

    tx_code = "ZP" + str(len(txs) + 1).zfill(3)
    tx = [tx_code, kind, amount]
    txs.append(tx)
    return tx


def benchmark(sizes, number=20):
    """Với từng n: đo một lần net_rec và net_loop bằng timeit, kết quả mili giây mỗi lần."""
    results = []
    for size in sizes:
        txs = make_big_txs(size)
        recursive_time = timeit.timeit(lambda: net_rec(txs), number=number)
        loop_time = timeit.timeit(lambda: net_loop(txs), number=number)
        results.append((size, recursive_time * 1000 / number, loop_time * 1000 / number))
    return results


def recursion_fails(n):
    """True nếu net_rec trên make_big_txs(n) gặp RecursionError, False nếu chạy được."""
    txs = make_big_txs(n)
    try:
        net_rec(txs)
    except RecursionError:
        return True
    return False
