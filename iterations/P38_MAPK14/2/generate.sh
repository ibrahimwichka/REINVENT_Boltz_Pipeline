#!/bin/bash
#SBATCH --job-name=p38_generate_iter2
#SBATCH --output=iterations/P38_MAPK14/2/generation/generate_%j.log
#SBATCH --error=iterations/P38_MAPK14/2/generation/generate_%j.err
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=03:00:00
#SBATCH --partition=gpu
#SBATCH --gpus-per-node=1
#SBATCH --account=bio220114-gpu

echo "Job started: $(date)"
echo "Running on node: $HOSTNAME"

source ~/.bashrc
conda activate reinvent4

cd /anvil/projects/x-bio220114/abcxyz/REINVENT_Boltz_Pipeline

mkdir -p iterations/P38_MAPK14/2/generation

echo "Generating molecules from the fine-tuned Iteration 2 model..."
reinvent -l iterations/P38_MAPK14/2/generation/reinvent.log \
         iterations/P38_MAPK14/2/generation/sampling.toml

echo "Generation complete: $(date)"
echo "Output: iterations/P38_MAPK14/2/generation/generated_molecules.csv"
