#!/bin/bash
#SBATCH --job-name=p38_tl_iter2
#SBATCH --output=iterations/P38_MAPK14/2/generation/tl_%j.log
#SBATCH --error=iterations/P38_MAPK14/2/generation/tl_%j.err
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=1:00:00
#SBATCH --partition=gpu
#SBATCH --gpus-per-node=1
#SBATCH --account=bio220114-gpu

# Fine-tunes the generative model on the top-K corpus from Iteration 1.
# Submit FROM THE REPO ROOT:
#   mkdir -p iterations/P38_MAPK14/2/generation
#   sbatch iterations/P38_MAPK14/2/generation/transfer_learning.sh

echo "Job started: $(date)"
echo "Running on node: $HOSTNAME"

source ~/.bashrc
conda activate reinvent4

# CHANGE abcxyz to your own personal folder code.
cd /anvil/projects/x-bio220114/abcxyz/REINVENT_Boltz_Pipeline

mkdir -p iterations/P38_MAPK14/2/generation

# Fail early with a clear message if the corpus is missing, rather than
# letting REINVENT4 produce a confusing stack trace.
CORPUS=iterations/P38_MAPK14/1/transfer_learning/topk.smi
if [ ! -s "$CORPUS" ]; then
    echo "ERROR: $CORPUS is missing or empty."
    echo "Run gate_and_select.py before submitting this job."
    exit 1
fi
echo "Training corpus: $(wc -l < "$CORPUS") molecules"

echo "Starting transfer learning..."
reinvent -l iterations/P38_MAPK14/2/generation/tl.log \
         iterations/P38_MAPK14/2/generation/transfer_learning.toml

echo "Transfer learning complete: $(date)"
echo "Checkpoints written to iterations/P38_MAPK14/2/generation/"
ls -la iterations/P38_MAPK14/2/generation/*.chkpt* 2>/dev/null
