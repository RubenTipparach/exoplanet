#!/bin/bash
# Everything that must pass before a push (CLAUDE.md section 10). Then look at the shots of every changed page.
cd "$(dirname "$0")/.." || exit 1
fail=0; step() { local n=$1; shift; if out=$("$@" 2>&1); then echo "ok    $n"; else echo "FAIL  $n"; echo "$out" | tail -20; fail=1; fi; }
dashes() { ! LC_ALL=C.UTF-8 grep -rnIP '\x{2014}|\x{2013}' --exclude-dir=.git --exclude-dir=.claude --exclude-dir=node_modules .; }
nobodies() { ! grep -rliwE 'mpfb2?|makehuman' data docs/mockups assets 2>/dev/null | grep .; }
step "rules"          node --test tests/core.test.mjs
step "game"           node --test tests/game.test.mjs tests/log.test.mjs
step "space and wild" node --test tests/space.test.mjs
step "server"         node --test tests/serve.test.mjs
step "leaders"        node --test tests/leaders.test.mjs
step "data inlined"   node tools/build_data.mjs --check
step "packs"          python3 tools/build_packs.py --check
step "specs"          openspec validate --all
step "no dashes"      dashes
step "no MakeHuman"   nobodies
step "lists"          node tools/mockups/check.mjs
exit $fail
