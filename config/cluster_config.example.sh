# Copy to cluster_config.sh and customize. Trusted shell configuration.
ORCA_BIN=/absolute/path/to/orca
ORCA_MODULE=""     # e.g. apps/orca/6.1.1
PARTITION=""
ACCOUNT=""
NPROCS=16
MEM_MB=65536
MAXCORE=3000
WALLTIME=72:00:00
FUNCTIONAL=PBE
BASIS=def2-SVP
AUX_BASIS=def2/J
RI_KEYWORD=RI
DISPERSION=D4
SOLVENT=Water    # empty for gas phase
POPULATION=1
SCF_ITER=300
GEOM_ITER=300
