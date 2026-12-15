#!/bin/bash
#SBATCH --job-name=plant_emission_damages_S6  	# Job name
#SBATCH --nodes=1                    		# Number of nodes
#SBATCH --ntasks=1                   		# Number of tasks
#SBATCH --cpus-per-task=1            		# Number of CPU cores per task
#SBATCH --time=7:00:00              		# Time limit (HH:MM:SS)
#SBATCH --mail-type=END,FAIL         		# Mail events (NONE, BEGIN, END, FAIL, ALL)
#SBATCH --mail-user=maxchien@princeton.edu  # email address

# Navigate to the executable directory
cd /scratch/network/mc7656/GCAM/final/analysis
uv run python -u get_emissions_and_damages_by_plant.py S6