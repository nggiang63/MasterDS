# Bài tập 1 – Toán rời rạc và Thuật toán (CH KHDL QH2026)

Nhóm 3: Hoàng Kim Giáp, Nguyễn Thị Giang, Đỗ Thảo Giang, Nguyễn Thị Thu Huệ. Giảng viên: PGS.TS Nguyễn Thị Hồng Minh.

> **Bản v2 (đã rà soát).** Thư mục này là bản sao của `Homework01/` (commit `edbcd52`) kèm các chỗ
> sửa và bổ sung; bản gốc được giữ nguyên. Danh sách thay đổi: xem `REVIEW.md`.
> `report/main.pdf` **chưa có** trong bản v2 và phải biên dịch lại từ mã LaTeX (`make report`).

Báo cáo: `report/main.pdf`, định dạng Springer LNCS (`llncs.cls` v2.26 và `splncs04.bst` đi kèm trong `report/`; không áp giới hạn số trang). Mã nguồn: `code/`.

| Bài | Nội dung | Mã nguồn |
|---|---|---|
| 1 | Giải bài toán bằng thuật toán | – |
| 2 | Phương pháp quay lui, minh họa Subset Sum | `code/backtracking/subset_sum.py` |
| 3 | Edit distance / WER trên LibriSpeech + Whisper | `code/editdist/`, `code/experiments/` |

## Chạy lại toàn bộ

Yêu cầu: Python ≥ 3.10, `xelatex` + `bibtex` (TeX Live), `ffmpeg` (chỉ để sinh lại giả thuyết ASR).

```bash
pip install -r requirements.txt
make all        # tải dữ liệu -> kiểm thử -> thực nghiệm -> biên dịch PDF
```

Các bước riêng lẻ:

```bash
make data          # tải LibriSpeech test-clean (346 MB) và sinh giả thuyết Whisper -> code/data/hypotheses.csv
make test          # pytest: đối chiếu mọi thuật toán với rapidfuzz, tiên đề metric, dữ liệu thật
make experiments   # sinh code/results/*.csv, report/figures/*.pdf, report/tables/*.tex
make report        # biên dịch report/main.pdf
make quick         # bản thực nghiệm rút gọn (vài phút) để thử nhanh
cd code && python -m experiments.run_all --only E1 E4   # chỉ chạy lại vài bước (E0–E5, B2), giữ kết quả các bước khác
```

`Makefile` dùng lệnh Unix (`python3`, `mkdir -p`, `curl`, `tar`), nên chạy trên Linux, macOS hoặc
WSL. Trên Windows (PowerShell) chạy trực tiếp các lệnh tương ứng:

```powershell
pip install numpy pandas matplotlib rapidfuzz pytest
cd code
python -m pytest -q                     # kiểm thử
python -m experiments.run_all           # thực nghiệm (thêm --quick để thử nhanh)
python -m experiments.check_int_cost    # phép thử phụ: chi phí số nguyên lớn của CPython
cd ..\report
xelatex main; bibtex main; xelatex main; xelatex main
```

Lưu ý: chạy lại `experiments.run_all` sẽ ghi đè các bảng, hình và `tables/numbers.tex` bằng số đo
thời gian của máy đang chạy. Các số tất định (WER, S/D/I, số nút quay lui, số lời gọi) không đổi;
các số thời gian và bộ nhớ thì có, và phần nhận xét trong báo cáo cần được đọc lại cho khớp.

`code/data/hypotheses.csv` đã được đính kèm sẵn. Vì vậy `make test experiments report` chạy được
mà không cần GPU, không cần `torch`/`transformers` và không cần tải âm thanh.

Chạy minh họa quay lui với vết chạy tay:

```bash
cd code && python -m backtracking.subset_sum
```

## Cấu trúc

```
code/
  editdist/algorithms.py   6 thuật toán: đệ quy thuần, đệ quy có ghi nhớ, QHĐ bảng đầy đủ (+ truy vết),
                           QHĐ hai hàng, QHĐ dải hẹp Ukkonen (+ nhân đôi ngưỡng), bit-parallel Myers
  editdist/text.py         chuẩn hóa văn bản, WER/CER mức câu và mức tập, thống kê S/D/I
  backtracking/            Subset Sum: vét cạn vs quay lui có cắt nhánh
  data/make_hypotheses.py  transcript LibriSpeech + giả thuyết Whisper-tiny.en / base.en
  experiments/run_all.py   mọi thực nghiệm; sinh hình, bảng và tables/numbers.tex (các con số trong lời văn)
  experiments/check_int_cost.py  phép thử phụ cho nhận xét "hệ số mũ hơi lớn hơn 2"
  tests/                   kiểm thử pytest
report/
  main.tex (LNCS), llncs.cls, splncs04.bst, sections/*.tex, refs.bib,
  figures/ (sinh tự động), tables/ (sinh tự động)
```

## Dữ liệu và giấy phép

- **LibriSpeech test-clean** (Panayotov và cộng sự, 2015), giấy phép CC BY 4.0,
  <https://www.openslr.org/12>. Gồm 2620 câu của 40 người nói.
- **Giả thuyết ASR** sinh bởi `openai/whisper-tiny.en` và `openai/whisper-base.en` (giấy phép MIT),
  giải mã tham lam (greedy) với batch 32, fp16 trên GPU. Văn bản được chuẩn hóa bằng
  `EnglishTextNormalizer` của Whisper, sau đó chuyển chữ thường và bỏ dấu câu.

## Khai báo dùng AI

Báo cáo và mã nguồn được soạn với sự hỗ trợ của Claude Code. Chi tiết nằm ở mục
"Khai báo sử dụng công cụ AI" cuối báo cáo.
