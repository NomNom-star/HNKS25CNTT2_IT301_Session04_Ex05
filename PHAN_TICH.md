# Phân tích và thiết kế: ZaloPay Wallet History CLI

## 1. Input / Output

| Chức năng | Input | Output khi bình thường | Trường hợp biên / lỗi |
|---|---|---|---|
| 1. Xem số dư | Danh sách giao dịch `[[mã, loại, số tiền], ...]` | In số dư, cách tính và số giao dịch. Nếu lịch sử không quá 500 giao dịch, in thêm khoản CHI lớn nhất. | Lịch sử rỗng có số dư 0; nếu không có giao dịch CHI thì `largest_spend` trả `None`. Trên 500 giao dịch dùng vòng lặp, không gọi đệ quy. |
| 2. Nạp hoặc chi | Loại `NAP`/`CHI`, số tiền dạng chuỗi | Thêm giao dịch mã tiếp theo, in mã và số dư mới. | Loại sai: `Lỗi: Loại phải là NAP hoặc CHI`; tiền rỗng, không phải số nguyên, bằng 0 hoặc âm: `Lỗi: Số tiền phải là số nguyên dương`; chi vượt số dư: `Lỗi: Số dư không đủ: còn <tiền>`. Chi đúng bằng số dư được chấp nhận. Khi lỗi, lịch sử không thay đổi. |
| 3. Nạp lịch sử dài | Không cần input; tạo giao dịch giả lập bằng `make_big_txs` | Nạp dữ liệu để lịch sử đạt 20.006 giao dịch và in số lượng. | Khi lịch sử đã dài hơn 20.006, không thêm giao dịch âm hoặc làm giảm lịch sử. |
| 4. Đo đệ quy và vòng lặp | Các kích thước 200, 400, 800; số lần đo `number=20` | In thời gian trung bình mỗi lần gọi (ms) của `net_rec` và `net_loop`; kiểm tra đệ quy với 5.000 giao dịch. | Với 5.000 giao dịch, `net_rec` dự kiến gặp `RecursionError`; `recursion_fails` trả `True`. |
| 5. Thoát | Lựa chọn `5` | In `Đã đăng xuất ví. Tạm biệt!` và kết thúc. | Lựa chọn không thuộc 1–5: `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5.` rồi hiện lại menu. |

## 2. Luồng chương trình

1. Tạo lịch sử ban đầu bằng `make_txs()`.
2. Hiện menu và đọc lựa chọn.
3. Nếu chọn 1: gọi `balance`. Hàm chọn `net_rec` khi số giao dịch không quá `RECURSION_SAFE = 500`, ngược lại gọi `net_loop`. Nếu lịch sử ngắn, gọi thêm `largest_spend`.
4. Nếu chọn 2: đọc loại và số tiền, gọi `add_tx`. Hàm kiểm tra loại, số tiền, số dư trước khi thêm giao dịch. Nếu phát sinh `ValueError`, menu in thông báo lỗi và tiếp tục chạy.
5. Nếu chọn 3: tạo các giao dịch giả lập còn thiếu để lịch sử đạt 20.006 giao dịch.
6. Nếu chọn 4: gọi `benchmark((200, 400, 800))`, in bảng thời gian và gọi `recursion_fails(5000)`.
7. Nếu chọn 5: in lời chào và thoát. Các lựa chọn khác in thông báo không hợp lệ rồi quay lại menu.

Mã giả:

```text
Tạo txs = make_txs()
Lặp:
    Hiện menu, đọc choice
    Nếu choice = 1: in summary(txs)
    Nếu choice = 2:
        đọc kind và amount
        thử add_tx; nếu lỗi thì in lỗi
    Nếu choice = 3: thêm giao dịch giả lập đến khi đủ 20.006 giao dịch
    Nếu choice = 4: đo benchmark và kiểm tra đệ quy 5.000 giao dịch
    Nếu choice = 5: in lời chào, thoát vòng lặp
    Trường hợp khác: in lựa chọn không hợp lệ
```

## 3. Call stack của `net_rec`

Với ba giao dịch, các lời gọi được xếp chồng như sau:

```text
net_rec(txs, 0)  -- xử lý giao dịch thứ nhất
  net_rec(txs, 1)  -- xử lý giao dịch thứ hai
    net_rec(txs, 2)  -- xử lý giao dịch thứ ba
      net_rec(txs, 3)  -- i == len(txs), trả về 0 (điều kiện dừng)
```

Khi lời gọi ở `i = 3` trả về, các khung lần lượt được gỡ theo thứ tự ngược lại. Với `n` giao dịch, có tối đa `n + 1` lời gọi/khung đồng thời nếu tính cả lời gọi ở điều kiện cơ sở. Bộ nhớ phụ cho call stack là **O(n)**. Hàm dùng chỉ số `i + 1`, không tạo list con và không dùng vòng lặp.

Trên môi trường chạy bài này:

- Python: **3.13.5**.
- `sys.getrecursionlimit()`: **1000**.
- Vì mỗi giao dịch tạo thêm một tầng gọi hàm, 5.000 giao dịch cần khoảng 5.001 khung gọi, vượt giới hạn đệ quy mặc định nên phát sinh `RecursionError`.

## 4. Đệ quy và vòng lặp

Số đo tham khảo được lấy trên môi trường Python 3.13.5 bằng `timeit`, `number=20`; mỗi ô là thời gian trung bình một lần gọi, đơn vị ms. Thời gian thực tế thay đổi theo máy và tải hệ thống.

| n | Đệ quy (ms) | Vòng lặp (ms) |
|---:|---:|---:|
| 200 | 0.034 | 0.008 |
| 400 | 0.076 | 0.013 |
| 800 | 0.142 | 0.038 |

| Tiêu chí | Đệ quy (`net_rec`) | Vòng lặp (`net_loop`) |
|---|---|---|
| Thời gian | Thường chậm hơn do chi phí gọi hàm ở từng tầng. | Thường nhanh hơn vì xử lý tuần tự trong một hàm. |
| Bộ nhớ phụ | O(n) do cần stack các lời gọi. | O(1), chỉ cần biến tổng và biến giao dịch hiện tại. |
| An toàn với lịch sử dài | Có thể vượt giới hạn stack và gây `RecursionError`. | Phù hợp với lịch sử dài, không tăng độ sâu lời gọi hàm. |

Không nên sửa bằng cách tăng giới hạn đệ quy vì cách đó chỉ đẩy ngưỡng lỗi lên cao hơn, không loại bỏ việc mỗi giao dịch chiếm một khung stack. Lịch sử đủ lớn vẫn có thể gây tràn stack hoặc tiêu tốn nhiều bộ nhớ. Giải pháp an toàn là giữ đệ quy cho lịch sử ngắn và tự động chuyển sang vòng lặp khi vượt 500 giao dịch.

## 5. Cách kiểm tra

Chạy lệnh:

```bash
python kiem_tra.py
```

Bộ kiểm tra gồm 7 mục: số dư đệ quy/vòng lặp; chọn cách tính theo độ dài; phát hiện `RecursionError`; khoản chi lớn nhất; thêm giao dịch và dữ liệu sai; benchmark; chạy thử menu tự động.
