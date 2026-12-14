# Rà soát Bài tập 1 so với đề bài (14/12/2026)

**v1** là `Homework01/` tại commit `edbcd52` ("Homework01: code + reports"), bản mới nhất đã pull
về. **v2** là thư mục này (`Homework01_v2/`): bản sao của v1 kèm các chỗ sửa. v1 không bị thay
đổi; chưa có gì được commit hay push.

## Kết luận ngắn

v1 **đúng hướng và đủ nội dung đề yêu cầu** ở cả ba bài; kết quả chính (WER 5.65% và 4.27%, các
chứng minh, các bảng số liệu) không sai. v1 còn **13 mục** cần xử lý, chia ba loại:

| Loại | Số mục | Nghĩa là |
|---|---|---|
| **Chưa làm được** | 5 | v1 không đáp ứng yêu cầu "mã nguồn có thể chạy lại" khi chạy trên Windows |
| **Sai** | 3 | v1 viết một điều không đúng với số liệu hoặc với mã |
| **Thiếu** | 5 | v1 để lại chỗ người chấm có thể hỏi mà báo cáo chưa trả lời |

v2 đã xử lý cả 13/13 mục. Còn 2 việc nhóm phải tự làm (mục F).

## A. v1 chưa làm được: mã không chạy lại được trên Windows

Đề yêu cầu "mã nguồn có thể chạy lại". v1 chạy được trên Linux (máy của nhóm) nhưng không chạy
được trên Windows. Cả 5 mục đã được tái hiện trực tiếp trên Windows 11, Python 3.14.

| Mã | Vị trí trong v1 | v1 chưa làm được gì | Bằng chứng | v2 |
|---|---|---|---|---|
| C1 | `code/editdist/algorithms.py:102` | Đặt stack 512 MB cho luồng chạy A2. Windows không cho phép từ 256 MB trở lên | `pytest`: **3/16 test lỗi** (`ValueError: size not valid: 536870912 bytes`) | Đã sửa: lùi về 64 MB rồi 16 MB. `pytest` đạt 16/16 |
| C2 | `code/editdist/algorithms.py:60-83` (`memo_topdown`) | Bảng nhớ không được giải phóng sau mỗi lời gọi (hàm đệ quy tự tham chiếu qua closure, tạo rác vòng) | Bộ nhớ tiến trình tăng từ 419 MB lên 800 MB sau 300 lời gọi; `run_all` dừng với `MemoryError` trên máy 8 GB | Đã sửa: xóa bảng khi lời gọi kết thúc. Bộ nhớ giữ ở 420 MB |
| C3 | `code/experiments/run_all.py`: 12 lệnh `write_text` (dòng 191 đến 714) và `read_text` dòng 699 | Ghi và đọc tệp không chỉ định mã hóa. Windows mặc định `cp1252`, không ghi được tiếng Việt | `UnicodeEncodeError: 'charmap' codec can't encode character 'ố'` khi ghi tiêu đề bảng | Đã sửa: thêm `encoding="utf-8"` |
| C4 | `code/experiments/run_all.py:624` | Gọi `git --version` không bắt lỗi. Máy không có `git` trong PATH thì script dừng ngay từ đầu | `FileNotFoundError: [WinError 2]` | Đã sửa: bỏ qua khi không có `git` |
| C5 | `Makefile:5,16` và `README.md` | `Makefile` dùng `python3`, `mkdir -p`, `curl`, `tar`. `README.md` không nói chỉ chạy được trên Linux, không có hướng dẫn cho Windows | Đọc tệp | Đã bổ sung hướng dẫn Windows vào `README.md` (`Makefile` giữ nguyên) |

Sau khi sửa, `run_all --quick` chạy hết cả 7 bước trên Windows (thử trong một bản sao tạm, không
ghi đè bảng số liệu của nhóm).

## B. v1 sai

| Mã | Vị trí trong v1 | v1 viết | Vì sao sai | v2 |
|---|---|---|---|---|
| S1 | `report/sections/bai3.tex:389-390` | "A4 tăng nhẹ ở tỉ lệ lỗi cao chỉ vì giả thuyết dài ra do các từ bị chèn" | Sinh lại dữ liệu với cùng hạt giống: giả thuyết dài 2 032 từ (mức 20%) và 2 090 từ (mức 40%), so với tham chiếu 2 039 từ. Ở mức 20% giả thuyết còn **ngắn hơn**, mà A4 vẫn chậm hơn 10% | Đã sửa: bỏ lời giải thích sai; nói rõ là thay đổi hằng số mỗi ô cộng với nhiễu, chưa tách riêng |
| S2 | `code/backtracking/subset_sum.py:10-11` (chú thích) | "không thể chọn w[i] (và mọi số sau nhỏ hơn hoặc bằng nên chỉ còn nhánh không chọn)" | Lập luận ngược: số đứng sau nhỏ hơn nên **vẫn có thể** chọn được. Mã chạy đúng, chỉ chú thích sai | Đã sửa chú thích |
| S3 | `report/sections/bai3.tex:356` | Bảng A3 cho bản ghi 20 000 từ tốn "khoảng 12 GB" | Tính với 30 byte mỗi ô (đo ở n = 1606, khi mới 73% số ô vượt 256). Ở n = 20 000 gần như mọi ô vượt 256, mỗi ô tốn 8 + 28 = 36 byte, tức khoảng 14 GB | Đã sửa thành khoảng 14 GB kèm lý do, ở cả `bai3.tex` và `ai_usage.tex` (nơi con số này được nhắc lại). Kết luận của đoạn không đổi |

## C. v1 thiếu

| Mã | Vị trí trong v1 | v1 thiếu gì | v2 |
|---|---|---|---|
| T1 | `report/sections/bai1.tex` (cả bài) và `report/refs.bib` | Bài 1 không trích giáo trình hay bài giảng nào. `kleinberg2006` và `clrs2022` có trong `refs.bib` nhưng không được trích ở đâu, nên **không hiện** trong danh mục tài liệu của PDF | Đã bổ sung một câu trích dẫn ở đầu Bài 1 |
| T2 | `report/sections/bai2.tex:233-236` và `report/tables/backtracking.tex` | Bảng cho số nghiệm trung vị **bằng 0** với mọi n ≤ 12, trong khi lời văn nói T ở giữa là "trường hợp khó: số nghiệm lớn nhất". Không có lời giải thích | Đã bổ sung: số tập con còn ít so với số giá trị tổng có thể nhận; khi đó quay lui đóng vai trò chứng minh vô nghiệm |
| T3 | `report/sections/bai2.tex:153` | Nói Subset Sum là NP-đầy đủ nhưng không nhắc quy hoạch động O(nT), trong khi đề liệt kê quy hoạch động là một phương pháp | Đã bổ sung ghi chú về thời gian giả đa thức |
| T4 | `report/sections/bai3.tex:310-314` | Giải thích hệ số mũ lớn hơn 2 chỉ là giả thuyết ("một nguyên nhân có thể là"), không có phép thử | Đã bổ sung script `code/experiments/check_int_cost.py` và ghi rõ hiệu ứng này chưa giải thích hết (chi phí mỗi ô của A4 tăng từ 130 lên 220 ns) |
| T5 | `report/sections/bai3.tex:323` và `report/tables/scaling.tex` | Thời gian A5 tăng hơn 7 lần từ n = 1606 lên 3220 (104.6 lên 775.1 ms), lệch khỏi dự báo 4 lần, không được giải thích | Đã bổ sung: dạng bậc thang do nhân đôi ngưỡng (k cuối = 16, 16, 32, 80, 256) |

Hai chỉnh sửa nhỏ đi kèm trong v2, không tính là lỗi của v1: chú thích hình cây ở Bài 2 nêu thêm
trường hợp đã hết phần tử (`bai2.tex:223-224`), và `bai3.tex:114` ghi mức stack dùng trên Windows
cho khớp với mã.

## D. Những gì v1 đã đúng (đã kiểm tra, không cần sửa)

| Hạng mục | Cách kiểm tra | Kết quả |
|---|---|---|
| Đối chiếu đề (`Homework 01.doc`) | Đọc từng yêu cầu của 3 bài và phần lưu ý | Đủ, xem bảng dưới |
| Số liệu tất định | Tính lại độc lập từ `hypotheses.csv` | Khớp: 2 620 câu, 53 027 từ, số lỗi 2 997 / 2 262, S/D/I, tỉ lệ câu đúng, CER |
| Thí nghiệm quay lui | Chạy lại với cùng hạt giống | Khớp cả 10 dòng của bảng |
| Cây ví dụ Subset Sum | So với vết chạy của chương trình | Khớp: 17 nút, 2 nghiệm |
| Số lời gọi của đệ quy thuần | Công thức đóng theo số Delannoy | Khớp: 2 193 844 ở n = 9; C(20,20) = 390 815 720 696 161 |
| Nhận định về số nguyên nhỏ và bộ nhớ | Đếm trực tiếp trên bảng | Khớp: tỉ lệ ô > 256 là 15% / 48% / 73%; 413 và 709 từ khác nhau |
| So sánh phân phối WER | Tính lại WER từng câu | Khớp: hơn 99% câu có WER ≤ 0.5; 4 đến 5 câu có WER > 0.8 |
| `report/main.pdf` | Trích văn bản từ PDF | 28 trang, khớp mã LaTeX, không còn chỗ để trống hay tham chiếu hỏng |
| Bảng phân công, khai báo AI | Đọc | Đã điền đủ |

| Yêu cầu của đề | Trong v1 | Đánh giá |
|---|---|---|
| Bài 1: nhận thức về "Giải bài toán bằng thuật toán" | Khái niệm, quy trình 8 bước, giới hạn tính toán, góc nhìn KHDL | Đủ (thiếu trích dẫn: T1) |
| Bài 2: ý tưởng, lược đồ, chứng minh tính đúng, độ phức tạp | Quay lui; có đủ cả bốn phần | Đủ |
| Bài 2: minh họa bằng bài toán cụ thể | Subset Sum, có ví dụ và thực nghiệm | Đủ (T2, T3) |
| Bài 2: một ứng dụng trong KHDL | Eclat, best-subset selection | Đủ |
| Bài 3: bài toán thực tiễn, dữ liệu thật | WER trên LibriSpeech + Whisper (nằm trong gợi ý của đề) | Đủ |
| Bài 3: ít nhất hai cách giải, so sánh | 6 thuật toán | Vượt yêu cầu |
| Bài 3: đánh giá lý thuyết và thực nghiệm | Có cả hai | Đủ (S1, S3, T4, T5) |
| Nộp PDF + mã chạy lại được | Có PDF; mã chỉ chạy trên Linux | **Chưa đạt trên Windows** (C1 đến C5) |
| Khai báo dùng AI | Có mục riêng, đã điền đủ | Đủ |

## E. Chưa kiểm tra được

- **Số đo thời gian và bộ nhớ** không được chạy lại: chúng phụ thuộc máy Linux của nhóm. v2 giữ
  nguyên toàn bộ bảng, hình và `tables/numbers.tex` của v1.
- **Mã LaTeX của v2 chưa được biên dịch** (máy rà soát không có TeX). Mới chỉ kiểm tra cân bằng
  ngoặc và môi trường.
- **Không xác nhận lại được `edbcd52` còn là bản mới nhất trên GitHub**: kết nối từ máy rà soát tới
  GitHub bị lỗi chứng chỉ. Bản clone khớp với `origin/master` tại thời điểm clone.

## F. Việc nhóm còn phải làm

1. **Biên dịch lại `report/main.pdf` cho v2** (`make report`, hoặc đưa thư mục `report/` lên
   Overleaf, chọn XeLaTeX). v2 chưa có PDF.
2. **Đọc lại ba chỗ viết thay nhóm trong v2** và sửa nếu không đúng:
   - câu trích dẫn mở đầu Bài 1 ("Tài liệu tham khảo chính của phần này là...");
   - dòng khai báo lượt rà soát thứ ba, thêm vào cuối `ai_usage.tex`;
   - con số "10–30%" của phép thử `check_int_cost` trong `bai3.tex`, đo trên máy Windows đang tải
     nặng. Nên chạy lại `python -m experiments.check_int_cost` trên máy đo chính và ghi số của máy đó.
Đã xác nhận, không cần sửa: báo cáo ghi "Khóa QH2026" (`report/main.tex:87,95`) là đúng với lớp của
nhóm; dòng "Khóa QH2023" trong tệp đề là của mẫu đề cũ.

## G. Danh sách tệp v2 khác v1

| Tệp | Mục liên quan |
|---|---|
| `code/editdist/algorithms.py` | C1, C2 |
| `code/experiments/run_all.py` | C3, C4 |
| `code/experiments/check_int_cost.py` (mới) | T4 |
| `code/backtracking/subset_sum.py` | S2 |
| `README.md` | C5 |
| `report/sections/bai1.tex` | T1 |
| `report/sections/bai2.tex` | T2, T3 |
| `report/sections/bai3.tex` | S1, S3, T4, T5 |
| `report/sections/ai_usage.tex` | S3; khai báo lượt rà soát này |
| `report/refs.bib` | giữ nguyên thứ tự họ tên tiếng Việt của tác giả bài giảng |
| `report/main.pdf` | không có trong v2, cần biên dịch lại |
| `REVIEW.md` (mới) | tệp này |
