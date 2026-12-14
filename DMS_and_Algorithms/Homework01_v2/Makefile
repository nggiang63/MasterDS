# Homework 01 – Toán rời rạc và Thuật toán
# make all      : dữ liệu -> kiểm thử -> thực nghiệm -> báo cáo PDF
# make quick    : thực nghiệm rút gọn (vài phút) + báo cáo

PY      ?= python3
CODE    := code
REPORT  := report
RAW     := $(CODE)/data/raw
HYP     := $(CODE)/data/hypotheses.csv

.PHONY: all quick data test experiments report clean

all: data test experiments report

$(RAW)/LibriSpeech/test-clean:
	mkdir -p $(RAW)
	curl -L -o $(RAW)/test-clean.tar.gz https://www.openslr.org/resources/12/test-clean.tar.gz
	tar xzf $(RAW)/test-clean.tar.gz -C $(RAW)

# Chỉ tải âm thanh khi phải sinh lại hypotheses.csv; nếu tệp đã có (bản nộp kèm sẵn)
# thì `make experiments` không tải gì.
$(HYP):
	$(MAKE) $(RAW)/LibriSpeech/test-clean
	cd $(CODE) && $(PY) -m data.make_hypotheses --root data/raw/LibriSpeech/test-clean --out data/hypotheses.csv

data: $(HYP)

test:
	cd $(CODE) && $(PY) -m pytest -q

experiments: $(HYP)
	cd $(CODE) && $(PY) -m experiments.run_all

quick: $(HYP)
	cd $(CODE) && $(PY) -m experiments.run_all --quick
	$(MAKE) report

report:
	cd $(REPORT) && xelatex -interaction=nonstopmode -halt-on-error main.tex >/dev/null \
	  && bibtex main >/dev/null \
	  && xelatex -interaction=nonstopmode -halt-on-error main.tex >/dev/null \
	  && xelatex -interaction=nonstopmode -halt-on-error main.tex >/dev/null
	@echo "Đã tạo $(REPORT)/main.pdf"

clean:
	cd $(REPORT) && rm -f *.aux *.log *.out *.toc *.bbl *.blg
	rm -rf $(CODE)/results $(CODE)/.pytest_cache
