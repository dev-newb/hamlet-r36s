#!/bin/bash
set -eu
# Run alongside libopening.a on the target Linux machine.
printf '{ global: replay_open; replay_step; replay_close; local: *; };\n' > exports.map
gcc -shared -Wl,--gc-sections,--version-script=exports.map,-u,replay_open,-u,replay_step,-u,replay_close,-z,defs -o libratnes.so libopening.a -lgcc_s -lpthread -ldl -lm
strip --strip-unneeded libratnes.so
