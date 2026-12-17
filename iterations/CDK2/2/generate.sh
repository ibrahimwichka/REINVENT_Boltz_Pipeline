#!/bin/bash
#SBATCH --job-name=cdk2_generate_iter2
#SBATCH --output=iterations/CDK2/2/generation/generate_%j.log
#SBATCH --error=iterations/CDK2/2/generation/generate_%j.err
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

mkdir -p iterations/CDK2/2/generation

echo "Generating molecules from the fine-tuned Iteration 2 model..."
reinvent -l iterations/CDK2/2/generation/reinvent.log \
         iterations/CDK2/2/generation/sampling.toml

echo "Generation complete: $(date)"
echo "Output: iterations/CDK2/2/generation/generated_molecules.csv"
