# Setting Up AMD GPU for Code Surgery Bot

## Prerequisites

- AMD Instinct MI300X GPU or MI250X
- AMD Developer Cloud account with GPU credits
- ROCm 6.x installed

## Step-by-Step Setup

### 1. Access AMD Developer Cloud

```bash
# Go to AMD Developer Cloud
https://www.amd.com/en/technologies/instinct/developer-cloud

# Get $100 credits (for hackathon participants)
# Request MI300X instance
```

### 2. Install ROCm

```bash
# SSH into your instance
ssh user@amd-instance-ip

# Update system packages
sudo apt update && sudo apt upgrade -y

# Install ROCm 6.x
wget -q -O - https://repo.radeon.com/rocm/rocm.gpg.key | sudo apt-key add -
echo 'deb [arch=amd64] https://repo.radeon.com/rocm/apt/debian focal main' | sudo tee /etc/apt/sources.list.d/rocm.list

sudo apt update
sudo apt install -y rocm-dkms
sudo apt install -y rocm-libs rocm-headers rocm-dev

# Add user to video group
sudo usermod -a -G video $USER
newgrp video

# Verify ROCm installation
rocm-smi
```

### 3. Install PyTorch with ROCm

```bash
# Create virtual environment
python -m venv code-surgery-env
source code-surgery-env/bin/activate

# Install PyTorch with ROCm
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/rocm6.0

# Verify GPU detection
python -c "import torch; print(torch.cuda.is_available())"
# Should print: True
```

### 4. Install vLLM with ROCm

```bash
# Clone and install vLLM
git clone https://github.com/vllm-project/vllm.git
cd vllm

pip install -e .
# The build will automatically detect ROCm

# Verify installation
python -c "import vllm; print(vllm.__version__)"
```

### 5. Download Models to GPU

```bash
# Create models directory
mkdir -p /mnt/models

# Download DeepSeek-Coder-33B-Instruct
# Option A: Using HuggingFace CLI (requires token)
pip install huggingface_hub
huggingface-cli login
huggingface-cli download deepseek-ai/deepseek-coder-33b-instruct --local-dir /mnt/models/deepseek-33b

# Option B: Using direct download (if HF mirror available)
# Takes 60-90GB of storage

# Download Llama-2-70B-Chat
huggingface-cli download meta-llama/Llama-2-70b-chat-hf --local-dir /mnt/models/llama2-70b

# Download Mistral-7B-Instruct
huggingface-cli download mistralai/Mistral-7B-Instruct-v0.1 --local-dir /mnt/models/mistral-7b
```

### 6. Start vLLM Inference Server

```bash
# Terminal 1: Start DeepSeek-Coder-33B server
python -m vllm.entrypoints.openai.api_server \
  --model /mnt/models/deepseek-33b \
  --port 8000 \
  --tensor-parallel-size 4 \
  --gpu-memory-utilization 0.9 \
  --dtype bfloat16

# Server will start at http://localhost:8000/v1
# OpenAI-compatible API endpoint
```

### 7. Test LLM Connection

```python
# test_llm.py
import openai

client = openai.OpenAI(
    api_key="not-needed",
    base_url="http://localhost:8000/v1"
)

response = client.chat.completions.create(
    model="deepseek-ai/deepseek-coder-33b-instruct",
    messages=[
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": "What is 2+2?"}
    ],
    temperature=0.7,
    max_tokens=100
)

print(response.choices[0].message.content)
```

## Running Code Surgery Bot

```bash
# Terminal 1: Start vLLM server (as above)

# Terminal 2: Start FastAPI backend
export MODEL_ENDPOINT=http://localhost:8000/v1
export GITHUB_TOKEN=your_github_token_here
export HF_TOKEN=your_huggingface_token_here

python app/fastapi_backend.py
# Runs at http://localhost:8000

# Terminal 3: Start Gradio UI
export MODEL_ENDPOINT=http://localhost:8000/v1
export GRADIO_PORT=7860

python app/gradio_app.py
# Runs at http://localhost:7860
```

## Performance Tips

### GPU Memory Optimization
```bash
# Check GPU memory
rocm-smi --showmeminfo

# Use smaller batch size if OOM
python -m vllm.entrypoints.openai.api_server \
  --model deepseek-33b \
  --max-model-len 4096 \
  --gpu-memory-utilization 0.8 \
  --tensor-parallel-size 4
```

### Inference Speed
```bash
# Tensor parallelism: Split model across GPUs
--tensor-parallel-size 4

# Better for MI300X (more VRAM per GPU)
# Faster inference on larger batches

# Use bfloat16 for speed (most AMD GPUs)
--dtype bfloat16
```

### Cost Optimization
```
AMD Developer Cloud pricing:
- MI300X: ~$0.40/hour
- $100 credits = ~250 hours

Optimization:
- Use smaller model (Mistral-7B) for routing
- Batch multiple reviews together
- Cache results when possible
- Use GPU only for LLM, not data processing
```

## Troubleshooting

### GPU Not Detected
```bash
# Check ROCm installation
rocm-smi

# Check GPU visibility
rocm-smi --showid

# If no devices: Check drivers
sudo dmesg | grep -i gfx

# Reinstall GPU drivers
sudo apt remove rocm-dkms
sudo reboot
sudo apt install rocm-dkms
```

### vLLM OOM Error
```bash
# Reduce model size
--tensor-parallel-size 8  # More parallel

# Or use smaller model
deepseek-ai/deepseek-coder-7b-instruct  # 7B instead of 33B

# Reduce max sequence length
--max-model-len 2048
```

### Slow Inference
```bash
# Check GPU utilization
watch -n 1 'rocm-smi'

# Should see >90% utilization
# If <50%: Add more concurrent requests (batching)

# Check vLLM logs
tail -f /tmp/vllm.log
```

## Cost Estimation

| Component | Cost | Notes |
|-----------|------|-------|
| MI300X GPU (1 hour) | $0.40 | Included in $100 AMC credits |
| PR Reviews (per 1000) | ~$5 | Based on token usage |
| GitHub API | Free | 5000 requests/hour (authenticated) |
| Total for Hackathon | $0-30 | Well within $100 budget |

## References

- [AMD ROCm Documentation](https://rocmdocs.amd.com/)
- [vLLM Documentation](https://docs.vllm.ai/)
- [AMD Developer Cloud](https://www.amd.com/en/technologies/instinct/developer-cloud)
