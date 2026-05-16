# Liberar GPU AMD/ROCm

Este ambiente detectou GPU AMD e `/dev/kfd`, mas o usuario `server` ainda nao tem
acesso aos grupos necessarios e o virtualenv esta com PyTorch CUDA, nao ROCm.

## Estado Atual Observado

```text
/dev/kfd: root:render, modo 660
/dev/dri/renderD*: root:render, modo 660
/dev/dri/card*: root:video, modo 660
usuario server: nao esta nos grupos render/video
torch: 2.12.0+cu130
torch.version.hip: null
torch.cuda.is_available(): false
```

## 1. Liberar Permissoes do Usuario

Execute no terminal com senha de sudo:

```bash
sudo bash scripts/setup_rocm_access.sh server
```

Depois faca logout/login ou reinicie a maquina. A nova sessao deve mostrar:

```bash
id
groups
```

Esperado:

```text
render video
```

## 2. Validar ROCm no Sistema

Depois do novo login:

```bash
rocminfo
ls -l /dev/kfd /dev/dri
```

`rocminfo` nao deve mais falhar com permissao em `/dev/kfd`.

## 3. Instalar PyTorch ROCm no Virtualenv

O virtualenv atual tem build CUDA. Para AMD, reinstale PyTorch ROCm:

```bash
bash scripts/install_pytorch_rocm.sh
```

O script usa por padrao:

```text
https://download.pytorch.org/whl/rocm6.4
```

Esse indice segue a instalacao ROCm/PyTorch indicada pela documentacao oficial
do PyTorch para Linux + pip + ROCm.

## 4. Validar PyTorch ROCm

```bash
.venv/bin/python - <<'PY'
import torch
print("torch:", torch.__version__)
print("hip:", getattr(torch.version, "hip", None))
print("cuda available:", torch.cuda.is_available())
print("device count:", torch.cuda.device_count())
if torch.cuda.is_available():
    print("device:", torch.cuda.get_device_name(0))
PY
```

Esperado:

```text
hip: <versao ROCm>
cuda available: True
device count: >= 1
device: AMD/Radeon...
```

No PyTorch, mesmo com ROCm, a API historica usada continua sendo
`torch.cuda.*`.

## 5. Regerar Evidencia do Projeto

```bash
.venv/bin/python scripts/capture_training_env.py
cat outputs/training_env.json
```

## 6. Rodar Treino Final

Quando a validacao acima estiver OK:

```bash
.venv/bin/python scripts/train_lora.py
.venv/bin/medical-assistant check-training
```

Para smoke test controlado:

```bash
.venv/bin/python scripts/train_lora.py --allow-cpu-smoke-test --max-records 8 --max-steps 1
```

O treino final da entrega nao deve usar `--allow-cpu-smoke-test`.

## Referencias Oficiais

- PyTorch local install: https://pytorch.org/get-started/locally/
- PyTorch previous ROCm wheels: https://pytorch.org/get-started/previous-versions/
- AMD ROCm PyTorch on Radeon/Ryzen: https://rocm.docs.amd.com/projects/radeon-ryzen/en/docs-6.4.4/docs/install/installrad/native_linux/install-pytorch.html
