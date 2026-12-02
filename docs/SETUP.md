# Working environment

Editor: **VS Code** (open this folder; accept the recommended extensions). Tasks are under *Terminal > Run Task*.

## Windows laptop (development)
1. Install Python (the code was tested on 3.13), Git and VS Code.
2. Follow "Start here" in `README.md`.
3. Optional, for answers written by a model: install Ollama, download a model once while online, then run `bf.py chat --model <name shown by "ollama list">`.
4. Optional OCR: install Tesseract with Tamil (`tam`) language data and add it to PATH.

Use Windows Terminal, and check how Tamil looks. Terminals often render Tamil script poorly; `/save` writes the answer to a page you can open in a browser.

## Ubuntu 24.04 GPU server (training)
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
# install the CUDA build of torch that matches your driver (pytorch.org), then:
pip install -r requirements-train.txt
python -m tests.smoke_train
sudo apt install tesseract-ocr tesseract-ocr-tam   # only if OCR is needed
```
Stop the cloud machine when it is not training.

## School PC (8 GB RAM, no GPU)
Needs Python, this folder, `data/processed/chunks.jsonl`, and for model answers Ollama plus the model file.
Copy everything by USB drive. Test with the network cable unplugged. No installer exists yet.
