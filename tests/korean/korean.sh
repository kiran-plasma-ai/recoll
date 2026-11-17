#!/bin/sh

topdir=`dirname $0`/..
. $topdir/shared.sh

initvariables $0

toptmp=${TMPDIR:-/tmp}/recolltsttmp
RECOLL_CONFDIR="$toptmp/korean"
export RECOLL_CONFDIR

mkdir -p "$RECOLL_CONFDIR"

cat > "$RECOLL_CONFDIR/recoll.conf" <<EOF
loglevel = 6
idxlogfilename = ${toptmp}/idxlogkorean
logfilename = ${toptmp}/logkorean
pyvirtualenv = ${RECOLL_VENV}

topdirs = $tstdata/korean/
hangultagger = Mecab
noaspell = 1

EOF

cp /dev/null "$RECOLL_CONFDIR/backends"

recollindex -z 2> /dev/null

(
    recollq -S url -q 제사장으로서
    # note: not stripping Recoll query as it would be different with ngrams
)  2> $mystderr > $mystdout

checkresult
