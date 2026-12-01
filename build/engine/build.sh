#!/bin/sh
# Build Euro-Office core (x2t and friends) from pristine sources plus our patches.
# See README.md. Runs on the laptop; there is no CI.
set -eu

# The whole file is read before any of it runs -- see
# notes/lessons-learned/scripts-and-builds.md for why, and for the measurement. A brace group plus the exit at the end.
{

HERE="$(cd "$(dirname "$0")" && pwd)"
# build/, one up: the scripts here and their inputs live beside each other.
BUILD="$(cd "$HERE/.." && pwd)"
. "$HERE/common.sh"
# Defines msvc_env(), which is a no-op off Windows.
. "$BUILD/windows/msvc-env.sh"
# The revisions to fetch. `lb payload canary` names a copy with upstream's
# main in place of the pins; nothing else should.
PINS="${PINS:-$BUILD/upstream/pins.toml}"
# The patch queues, a folder per repository; the canary names its own too.
PATCHES="${PATCHES:-$BUILD/upstream/patches}"
# A local clone to copy objects from, so iterating does not refetch 1.5 GB.
MIRROR="${MIRROR:-$HOME/ghorg/euro-office}"

# What the machine can actually link in parallel. The laptop keeps its old
# hardcoded 4 because it is being used for other things while it builds; a
# Linux build box is not, so let it use what it has.
# How much memory this process may actually use, in GB.
#
v8_jobs() { build_jobs; }

pin() {
    sed -n "s/^$1 *= *\"\([0-9a-f]*\)\".*/\1/p" "$PINS" | head -1
}

# The repo names under [repos], so `fetch` and pins.toml cannot drift apart.
pinned_repos() {
    sed -n '/^\[repos\]/,/^\[[a-z]/p' "$PINS" |
        sed -n 's/^\([A-Za-z0-9_-]*\) *=.*/\1/p'
}

remote_base() {
    sed -n 's/^base *= *"\(.*\)".*/\1/p' "$PINS" | head -1
}

# Where a repository is fetched from: its own address under [urls], else
# Euro-Office's.
repo_url() {
    url="$(sed -n '/^\[urls\]/,/^\[[a-z]/p' "$PINS" |
        sed -n "s/^$1 *= *\"\(.*\)\".*/\1/p" | head -1)"
    echo "${url:-$(remote_base)/$1.git}"
}

# depot_tools shells out to gsutil, which picks up ~/.boto and then fails on
# stale credentials even for public buckets -- and --no_auth no longer has any
# effect. Point it at an empty config so it uses the anonymous path. This is a
# local environment problem, not something to patch into V8.
# Windows, asked the two ways that answer it: MSYS2's uname under Git Bash,
# and the variable Windows itself sets.
on_windows() {
    case "$(uname -s)" in
    MINGW* | MSYS* | CYGWIN*) return 0 ;;
    esac
    [ "${OS:-}" = "Windows_NT" ]
}

setup_env() {
    # UTF-8 mode, because the builders print emoji and Windows does not default
    # to a codec that has them.
    #
    # build_3rdparty.py reconfigures its own stdout to UTF-8, so the parent's
    # messages are safe. Each component's nc-build.py runs as a separate
    # process and does not, and one of its lines -- the check mark on "already
    # present locally, skipping" -- reaches cp1252 and raises
    # UnicodeEncodeError. It fires only on the *second* pass over a component,
    # which is how an hour of successful building ended in a traceback about a
    # character.
    #
    # PYTHONUTF8 rather than PYTHONIOENCODING: it covers the files the builders
    # read as well as what they print, and every python cmake spawns inherits
    # it -- including the 3.14 out of hostedtoolcache that cmake finds rather
    # than the 3.12 on PATH.
    #
    # NoDefaultCurrentDirectoryInExePath goes, on the same machines. It is a
    # hardening switch that stops cmd.exe finding a program in its own current
    # directory, and upstream's batch files are written against the default:
    # boost's build.bat runs `call config_toolset.bat` from the directory the
    # file sits in, and with the variable set that is "not recognized as an
    # internal or external command" for a file that is right there. A shell
    # that sets it -- an agent's, a locked-down CI's -- otherwise stops boost
    # before anything has compiled. Unset for the build's children only.
    case "$(uname -s)" in
    MINGW* | MSYS* | CYGWIN*)
        export PYTHONUTF8=1
        unset NoDefaultCurrentDirectoryInExePath
        ;;
    # An `if` and not `[ ... ] && export`: the && list returns the test's
    # status, which is the case statement's status, which under set -e ends
    # setup_env on every machine that is not Windows.
    *)
        if [ "${OS:-}" = "Windows_NT" ]; then
            export PYTHONUTF8=1
            unset NoDefaultCurrentDirectoryInExePath
        fi
        ;;
    esac
    # V8 defaults to one compile job per core, and linking v8_monolith takes
    # roughly 2 GB a job, so a machine with fewer gigabytes than twice its cores
    # gets the build OOM-killed.
    #
    # No third-party library is downloaded prebuilt: everything we ship is
    # built here from the pins. Up to v9.3.5-2 upstream's cache wanted
    # Nextcloud credentials and so found nothing; v9.3.8 made it an anonymous
    # S3 bucket by default, and the first build on those pins took Euro-Office's
    # Boost, libxml2 and zlib-ng from it on the Mac and on Windows. Not an
    # option: there is no case for turning it back on.
    #
    # What this machine built, it keeps (core 0212): a local cache shared by
    # every build tree here, the release's included, so that a new tree takes
    # V8, ICU and Boost instead of building them again, an hour and more. The
    # key adds what upstream's leaves out: the scripts that build them, with
    # our patches (the git tree of Common/3dParty), and the compilers. Either
    # changing builds them again. LIBERA_3RDPARTY_CACHE moves the cache, which
    # the build container mounts there.
    export REMOTE_CACHE_TYPE=local
    export REMOTE_CACHE_DIR="${LIBERA_3RDPARTY_CACHE:-$HOME/.cache/libera/3rdparty}"
    recipe="$(git -C "$SRC/core" rev-parse HEAD:Common/3dParty 2>/dev/null || echo unfetched)"
    compilers="$({ uname -sm; cc --version; c++ --version; clang --version; cmake --version
        echo "${VCToolsVersion:-}"; } 2>/dev/null | cksum | cut -d' ' -f1)"
    export BASE_REMOTE_PATH="3rdparty/$(printf %.12s "$recipe")-$compilers"
    export V8_BUILD_JOBS="${V8_BUILD_JOBS:-$(v8_jobs)}"
    # Keep V8's object files between runs so an interrupted build resumes
    # rather than restarting from nothing.
    export V8_KEEP_BUILD_DIR="${V8_KEEP_BUILD_DIR:-1}"

    BOTO_CONFIG="$BUILD_ROOT/.boto-empty"
    # Unlink before creating. `: >` truncates, which needs write permission on
    # the *file*; unlink needs it on the directory. A build tree that docker
    # wrote leaves this one owned by root, so the first podman run into the
    # same tree could clone six repositories into a directory it owned and
    # then fail on a zero-byte file it did not -- "cannot create
    # /build/.boto-empty: Permission denied", forty lines further down.
    #
    # `|| true` because an unwritable *directory* is a different fault -- the
    # one the container's write probe reports -- and it should surface on the
    # create below, where the message names what the build was trying to do,
    # rather than here as a failure to remove something.
    rm -f "$BOTO_CONFIG" 2>/dev/null || true
    : > "$BOTO_CONFIG"
    export BOTO_CONFIG
}

require_case_sensitive() {
    # Not on Windows. This guard was measured on macOS, where APFS defaults to
    # case-insensitive and depot_tools minds; NTFS is case-insensitive too, and
    # Chromium's own Windows bots build on it, so the same test would refuse a
    # filesystem that is known to work. If a collision ever does appear there,
    # the answer is per-directory case sensitivity --
    # `fsutil file setCaseSensitiveInfo <dir> enable` -- rather than another
    # volume. Untested either way: no Windows build has been run yet.
    case "$(uname -s)" in
    MINGW* | MSYS* | CYGWIN*) return 0 ;;
    esac
    [ "${OS:-}" = "Windows_NT" ] && return 0

    d="$BUILD_ROOT/.casetest.$$"
    mkdir -p "$d" && : > "$d/CaseFile"
    if [ -e "$d/casefile" ]; then
        rm -rf "$d"
        echo "FATAL: $BUILD_ROOT is on a case-insensitive filesystem." >&2
        echo "       V8/depot_tools needs a case-sensitive one; pick another volume." >&2
        exit 1
    fi
    rm -rf "$d"
}

# git must never stop and ask, and `2>/dev/null || true` does not stop it:
# a credential prompt goes to /dev/tty, so the redirect cannot catch it and the
# `|| true` never runs. The build hangs instead, on a question nobody is
# watching, halfway through six clones.
#
# A public repository can still answer 401. GitHub throttles unauthenticated
# traffic and six clones of ~2 GB in a row is that pattern, at which point git
# asks who you are. With this it fails instead, which for the best-effort fetch
# below is the same thing as succeeding.
#
# ssh asks through a channel of its own, which neither variable reaches. A
# builder whose git config rewrites https://github.com/ to git@github.com:
# (the Windows one's does, because an ssh session cannot save HTTPS
# credentials) clones over ssh, and ssh, with no terminal, put GitHub's
# unknown host key to SSH_ASKPASS: on Git for Windows a dialog nobody could
# see, and a `payload build` that sat on its first clone for an hour. BatchMode
# makes that a failure in half a second (measured).
export GIT_TERMINAL_PROMPT=0
export GIT_ASKPASS=true
export GIT_SSH_COMMAND="${GIT_SSH_COMMAND:-ssh -o BatchMode=yes}"

fetch_repo() {
    repo="$1"
    sha="$(pin "$repo")"
    [ -n "$sha" ] || { echo "FATAL: no pin for $repo in pins.toml" >&2; exit 1; }
    dst="$SRC/$repo"

    if [ ! -d "$dst/.git" ]; then
        src="$(repo_url "$repo")"
        [ -d "$MIRROR/$repo/.git" ] && src="$MIRROR/$repo"
        echo "==> clone $repo from $src"
        # Only the pinned commit is fetched, below: the history is 0.9 GB of
        # core's 1.5, and nothing builds from it.
        git init --quiet "$dst"
        git -C "$dst" remote add origin "$src"
    fi

    # In the clone's own config, before the checkout, and on every run so an
    # older clone is corrected too. Git for Windows installs with
    # core.autocrlf=true in its *system* config, which rewrites every text
    # file on checkout, and the patch queue's context lines then match
    # nothing. The GitHub runner got away with a --global override; a machine
    # whose other checkouts want CRLF cannot. core.longpaths because V8's tree
    # is deeper than Windows' 260 characters, and a clone that hits it reports
    # "Filename too long", which reads like a corrupt repository.
    git -C "$dst" config core.autocrlf false
    git -C "$dst" config core.eol lf
    git -C "$dst" config core.longpaths true

    echo "==> $repo @ $sha"
    # By SHA, which GitHub serves for any commit it has. A tree cloned whole
    # before this keeps its history and fetches nothing it already has. A
    # mirror older than the pin falls back to upstream: it only saves traffic.
    git -C "$dst" cat-file -e "$sha^{commit}" 2>/dev/null ||
        git -C "$dst" fetch --quiet --depth 1 origin "$sha" ||
        git -C "$dst" fetch --quiet --depth 1 "$(repo_url "$repo")" "$sha" || {
            echo "FATAL: could not fetch $repo @ $sha from $(git -C "$dst" remote get-url origin)" >&2
            echo "       Every repository in pins.toml is public, so a request" >&2
            echo "       for a username here is usually GitHub throttling" >&2
            echo "       unauthenticated traffic." >&2
            echo "       Wait and run it again, or fetch from local clones:" >&2
            echo "           MIRROR=/path/to/clones lb payload build fetch" >&2
            echo "       Host key verification failed: git config rewrites the" >&2
            echo "       URL to ssh, which has never met github.com here." >&2
            echo "       Run ssh -T git@github.com once, by hand, and check the key." >&2
            exit 1
        }
    # A series that stopped halfway leaves git am's state behind, and the next
    # am then refuses to start ("previous rebase directory still exists"),
    # which is not the error that matters. Trees patched in place, as they
    # were before the queue was applied to one side, can carry it.
    if [ -d "$dst/.git/rebase-apply" ]; then
        git -C "$dst" am --abort 2>/dev/null || rm -rf "$dst/.git/rebase-apply"
    fi

    # The queue is applied in a scratch worktree, and the build tree then moves
    # to the result with one checkout, which rewrites only the files whose
    # content differs. Resetting the tree to the pin and applying the queue
    # there rewrote all 146 files the queue touches, 41 of them headers: make
    # goes by modification time, so one changed patch recompiled most of core.
    target="$sha"
    patches="$PATCHES/$repo"
    if [ -d "$patches" ] && [ -n "$(ls -A "$patches" 2>/dev/null)" ]; then
        echo "==> applying $(ls "$patches" | wc -l | tr -d ' ') patch(es) to $repo, to one side"
        work="$SRC/.$repo-patching"
        git -C "$dst" worktree remove --force "$work" 2>/dev/null || rm -rf "$work"
        git -C "$dst" worktree prune
        git -C "$dst" worktree add --quiet --detach "$work" "$sha"
        # No fuzz: a patch that stopped applying is news, not something to guess at.
        # --keep-cr because upstream keeps CRLF files (every .desktop HTML, for
        # one): git am parses a patch as mail, and mailinfo strips the trailing
        # CR from every line, after which no context matches and the patch is
        # rejected with nothing to suggest line endings were involved.
        # The worktree is left behind on a failure, mid-am, for a look.
        git -C "$work" am --keep-non-patch --keep-cr "$patches"/*.patch
        target="$(git -C "$work" rev-parse HEAD)"
        git -C "$dst" worktree remove --force "$work"
    else
        echo "==> no patches for $repo yet"
    fi
    # --force over anything edited by hand; clean for what a build or a patch
    # left untracked. Neither touches a file that is already as it should be.
    git -C "$dst" checkout --quiet --force --detach "$target"
    git -C "$dst" clean -qfdx
}

# git am makes a commit per patch. Without an identity it applies the series,
# fails at the first commit, and leaves the tree mid-am -- which reads as a
# rejected patch rather than an unconfigured machine. It used to stop here and
# ask for one, which a machine building the core's sdist from PyPI need not
# have, and which a scheduled task on the Windows builder did not see though
# its ssh sessions do. A commit's author comes from its patch; the committer is
# a local detail of a build tree, so one is supplied when git has none.
ensure_git_committer() {
    git config --get user.email >/dev/null && git config --get user.name >/dev/null && return 0
    export GIT_COMMITTER_NAME="${GIT_COMMITTER_NAME:-Libera build}"
    export GIT_COMMITTER_EMAIL="${GIT_COMMITTER_EMAIL:-build@libera.invalid}"
}

# ICU's data, cut down to what core reads: the character-set converters and the
# SASLprep profile, both for UnicodeConverter.cpp, the one file that calls ICU.
# 6.5 MB of the 31 on macOS; notes/21-startup-and-size.md has the measurement.
# ICU's configure reads the filter from ICU_DATA_FILTER_FILE, so it reaches
# upstream's builder on every platform with no patch. Its ok_marker knows
# nothing of the filter, so cmd_configure removes an ICU built under another
# one, or none, and has build_3rdparty.py build it again.
ICU_INSTALL="$OUT/core/third_party/install/icu"
ICU_FILTER="$HERE/icu-data-filter.json"

# A filter that never reached ICU's configure is silent: a full data library,
# a build that passes, and 25 MB more in the payload. Collation is the first
# thing the filter takes out, so its absence is the proof.
icu_data_filter_check() {
    set -- -type f \( -name 'libicudata*' -o -name 'icudt[0-9]*.dll' \)
    [ -n "$(find "$ICU_INSTALL" "$@")" ] || {
        echo "FATAL: no ICU data library under $ICU_INSTALL" >&2
        exit 1
    }
    full="$(find "$ICU_INSTALL" "$@" -exec grep -aq 'icudt[0-9]*l/coll/' {} \; -print)"
    [ -z "$full" ] || {
        echo "FATAL: ICU's collation data is still in $full:" >&2
        echo "       the data filter never reached ICU's configure (ICU_DATA_FILTER_FILE)." >&2
        exit 1
    }
    cp "$ICU_FILTER" "$ICU_INSTALL/libera-data-filter.json"
}

cmd_fetch() {
    require_case_sensitive
    ensure_git_committer
    mkdir -p "$SRC" "$OUT"
    # No argument means every pinned repo. Only core is built here; the rest are
    # the payload (sdkjs, web-apps) and the fonts x2t needs.
    for repo in ${*:-$(pinned_repos)}; do
        fetch_repo "$repo"
    done
}

# REMOTE_CACHE_TYPE only holds while upstream reads that name; what its builder
# printed is what happened. It says "fetched from remote" for the cache of this
# machine too, which says so first, naming the archive (core 0214). A library
# with no such line came from somewhere else.
refuse_prebuilt() {
    prebuilt="$(sed -n 's/^ *\[OK\] \([^ ]*\) fetched from remote.*/\1/p' "$1" |
        while read -r library; do
            grep -qE "\[LOCAL\] $library(-glibc[0-9.]+)?\.tar\.bz2 copied" "$1" ||
                echo "  $library"
        done)"
    [ -z "$prebuilt" ] && return 0
    echo "FATAL: a third-party library was downloaded prebuilt, not built here:" >&2
    echo "$prebuilt" >&2
    exit 1
}

cmd_configure() {
    setup_env
    # Before the toolchain check, so `cl` is on PATH by the time anything looks
    # for a compiler. On Windows without this, CMake picks up mingw's gcc and
    # configures a GNU build in silence.
    msvc_env
    # Before cmake, because everything this catches fails deep inside a
    # third-party build and in somebody else's words. V8's gn gen wants the
    # host's glib and fails *after* depot_tools has fetched V8 -- 991 seconds,
    # measured on Fedora 43 -- and ICU reports a missing libstdc++.a as
    # "Namespace support is required to build ICU". A second here, either way.
    echo "==> toolchain"
    sh "$HERE/toolchain.sh" check
    mkdir -p "$OUT/core"
    # OpenSSL comes from vcpkg on Windows, because it does not build here.
    #
    # `U1073: don't know how to make '"apps\apps.c"'` for a file that is
    # present and complete, from a rule byte-identical to its working
    # neighbour. notes/14-windows.md lists the ten things it is not, so that
    # nobody spends the day on it again. Everything else on Windows builds,
    # including V8, and one library should not hold that.
    #
    # EO_OPENSSL_FROM_SOURCE=1 goes back to building it, which is what anyone
    # trying to fix the real fault will want.
    # Positional parameters rather than a string, so a prefix containing a
    # space survives and the empty case adds no argument at all. cmd_configure
    # takes none of its own, so there is nothing to clobber.
    set --
    if [ "${EO_OPENSSL_FROM_SOURCE:-}" != 1 ] && on_windows; then
        # Assigned first, and checked. `set -- "-DX=$(failing_command)"` keeps
        # the status of `set`, which is 0, so a vcpkg that failed would hand
        # cmake `-DEO_CORE_OPENSSL_DIR=` -- defined, empty, openssl skipped and
        # then not found, surfacing as link errors in doctrenderer. An
        # assignment propagates the failure under set -e; -n catches the script
        # that exits 0 having printed nothing.
        openssl_prefix="$(sh "$BUILD/windows/vcpkg.sh" openssl)"
        [ -n "$openssl_prefix" ] || {
            echo "FATAL: vcpkg.sh openssl printed no prefix" >&2
            exit 1
        }
        set -- "-DEO_CORE_OPENSSL_DIR=$openssl_prefix"
        echo "==> $1"
    fi

    # Links get a ninja pool of their own on Windows, sized by memory, apart
    # from the compile job count. Measured on a 4-core, 8 GB machine: link.exe
    # peaks at 2.9 GB on x2tlib.dll, and x2tlib, docbuilder and x2t link at the
    # end side by side. Three jobs compile comfortably and then three links ask
    # for 9 GB; processes that can no longer start die with 0xC0000142
    # (STATUS_DLL_INIT_FAILED), three steps from the end of a three-hour build.
    # A cache variable, so it is set here and not at build time. Four gigabytes
    # a link rather than three: the compile jobs still run beside the links,
    # and at three an 8 GB machine gets two links plus a compiler, which is
    # the edge it already fell off once.
    if on_windows; then
        link_jobs=$(( ($(usable_gb) - 1) / 4 ))
        [ "$link_jobs" -lt 1 ] && link_jobs=1
        set -- "$@" "-DCMAKE_JOB_POOLS=link=$link_jobs" "-DCMAKE_JOB_POOL_LINK=link"
        echo "==> link jobs: $link_jobs (link.exe peaks near 3 GB)"
    fi

    # The Mac runs the editors' code in JavaScriptCore, not V8 (core 0210).
    # V8 14.6 cannot be built on macOS 14 at all: its libc++ needs std::atomic_ref,
    # which only the macOS 15.4 SDK has, and Xcode 16.3 needs macOS 15.
    # JavaScriptCore is the system's, which also takes half an hour off the
    # build. See notes/19-js-engine.md.
    if [ "$(uname -s)" = Darwin ]; then
        set -- "$@" -DUSE_JAVASCRIPT_CORE=1
        echo "==> doctrenderer on JavaScriptCore"
    else
        # Everywhere else V8 is built, and its fetch runs depot_tools, which
        # wants Python 3.11 or later, and gsutil, which refuses anything after
        # 3.13 ("gsutil requires Python version 3.9-3.13", on a builder whose
        # python3 was uv's 3.14); and depot_tools calls tarfile's
        # extractall(filter=), which 3.11 has only from 3.11.4 (jammy's is
        # 3.11.0). CMake takes the first Python it finds, so it
        # is given one both accept. Its own path, from itself: Windows needs
        # one CMake can run, and a candidate may be a uv shim. PYTHON_BIN is
        # cached.
        v8_python=""
        for candidate in python3.13 python3.12 python3.11 python3 python; do
            command -v "$candidate" >/dev/null 2>&1 || continue
            v8_python="$("$candidate" -c 'import sys, tarfile
if (3, 11) <= sys.version_info[:2] <= (3, 13) and hasattr(tarfile, "data_filter"):
    print(sys.executable)' 2>/dev/null)" || true
            [ -n "$v8_python" ] && break
        done
        [ -n "$v8_python" ] || {
            echo "FATAL: no Python 3.11.4 to 3.13, which V8's fetch needs (depot_tools" >&2
            echo "       wants 3.11 or later with tarfile filters, gsutil 3.13 or earlier)" >&2
            exit 1
        }
        set -- "$@" "-DPYTHON_BIN=$(winpath "$v8_python")"
        echo "==> python for V8's fetch: $v8_python"
    fi

    ICU_DATA_FILTER_FILE="$(winpath "$ICU_FILTER")"
    export ICU_DATA_FILTER_FILE
    if ! cmp -s "$ICU_FILTER" "$ICU_INSTALL/libera-data-filter.json"; then
        echo "==> ICU: not built with this data filter, so built again"
        rm -rf "$ICU_INSTALL" "$OUT/core/third_party/work/icu"
    fi
    # Upstream runs its third-party builder only while this is unset, and
    # caches it as set once it has run, so a pin that bumps a library's
    # recipe (Brotli at v9.3.8) was never rebuilt: configure failed on a
    # source file the old install lacked. Unset every time, as upstream's own
    # Docker build does; each library's ok_marker, which holds its recipe's
    # version, decides what is built again.
    set -- "$@" -UTHIRD_PARTY_PREPARED
    echo "==> cmake configure (no vcpkg toolchain: surface the plain-CMake gaps first)"
    cd "$OUT/core"
    # What configure rebuilds, it gives a new ok_marker, newer than this.
    : > "$OUT/core/.configure-started"
    # Teed rather than redirected: a configure that prints nothing for minutes
    # reads as hung, and build_3rdparty.py is minutes. The status goes through
    # a file because a pipeline's exit status is the last command's, and POSIX
    # sh has no pipefail.
    cmake_log="$OUT/core/cmake-configure.log"
    # `if cmake`, not `cmake; echo $?`: under set -e a failing cmake kills the
    # subshell before the echo runs, and the status file is never written. It
    # took the failure path anyway, because cat of a missing file is empty and
    # empty is not 0 -- right answer, wrong reason.
    {
        if cmake -G Ninja \
            -DCMAKE_BUILD_TYPE=Release \
            -DEO_CORE_OUTPUT_DIR="$OUT/core/bin" \
            -DEO_CORE_TOOLS_DIR="$OUT/core/tools" \
            "$@" \
            "$SRC/core" 2>&1
        then echo 0 > "$OUT/core/.cmake-status"
        else echo 1 > "$OUT/core/.cmake-status"
        fi
    } | tee "$cmake_log"
    [ "$(cat "$OUT/core/.cmake-status" 2>/dev/null)" = 0 ] || {
        failed_tree "$cmake_log"
        failing_rule "$cmake_log"
        named_logs "$cmake_log"
        exit 1
    }
    icu_data_filter_check
    refuse_prebuilt "$cmake_log"
    # A library built again can install headers older than the objects built
    # against the one it replaced: ninja compares times, so it kept those
    # objects, and kept the precompiled headers that clang then refused
    # ("has been modified since the precompiled header was built"). A pin
    # bump is rare, and the core compiles in well under the hour V8 takes:
    # everything is compiled again.
    if [ -f build.ninja ] &&
        [ -n "$(find "$OUT/core/third_party/install" -name ok_marker -newer "$OUT/core/.configure-started")" ]; then
        echo "==> a third-party library was built again: the core is compiled from clean"
        ninja -t clean > /dev/null
    fi
    # Every third-party library is installed now, and its ok_marker under
    # install/ is what tells the next configure not to build it again. What
    # built it is 3 GB or more (V8, depot_tools, OpenSSL, Boost, ICU) that
    # nothing reads after this. Kept until here so a failed build resumes.
    rm -rf "$OUT/core/third_party/work"
}

# What the failing component's source tree actually contains.
#
# build_3rdparty.py names the one that stopped -- "❌ openssl failed" -- and a
# build tool complaining it cannot make a source file is either a tool that
# cannot read the tree or a tree that is not there. Those want opposite fixes
# and the logs distinguish them badly, so list it.
failed_tree() {
    name="$(sed -n 's/.*[^a-z]\([a-z0-9_-]*\) failed with code.*/\1/p' "$1" | tail -1)"
    [ -n "$name" ] || return 0
    dir="$OUT/core/third_party/work/$name"
    echo >&2
    echo "--- $name's work tree: $dir ---" >&2
    if [ -d "$dir" ]; then
        ls -1 "$dir" 2>/dev/null | head -25 | sed 's/^/    /' >&2
        echo "    ($(find "$dir" -type f 2>/dev/null | wc -l | tr -d " ") files in all)" >&2
    else
        echo "    the directory does not exist" >&2
    fi
}

# The makefile rule a build tool could not satisfy.
#
# nmake says `don't know how to make '"apps\apps.c"'` and the file is right
# there, 18300 of them. The makefile is the missing half, and OpenSSL rewrites
# its own -- `depend` runs util/add-depends.pl before the real build -- so the
# one on disk is not the one Configure wrote. Print where the name occurs.
failing_rule() {
    want="$(sed -n "s/.*don't know how to make '\"*\([^'\"]*\)\"*'.*/\1/p" "$1" | tail -1)"
    [ -n "$want" ] || return 0
    name="$(sed -n 's/.*[^a-z]\([a-z0-9_-]*\) failed with code.*/\1/p' "$1" | tail -1)"
    mk="$OUT/core/third_party/work/$name/makefile"
    [ -f "$mk" ] || return 0
    echo >&2
    echo "--- where $mk mentions $want ---" >&2
    # Tabs made visible. nmake tells a recipe line from a dependency line by
    # the leading tab, so a rule indented with spaces turns its own command
    # into more dependencies -- which is exactly what "don't know how to make
    # <a file that is right there>" looks like.
    grep -n -F "$want" "$mk" 2>/dev/null | head -5 |
        sed 's/\t/<TAB>/g; s/^/    /' >&2
    # Counted, not rendered. This printed `<CR>` markers once and MSYS2's grep
    # strips the CR before sed can see one, so a perfectly normal CRLF makefile
    # read as Unix line endings and sent a whole round of debugging the wrong
    # way. A byte count cannot lie the same way.
    echo "    ($(tr -cd '\r' < "$mk" | wc -c | tr -d ' ') CR bytes in $(wc -l < "$mk" | tr -d ' ') lines)" >&2

    # The rule above it, which is the point.
    #
    # Grepping for the name alone prints the broken rule and nothing to compare
    # it against. OpenSSL compiled apps\app_rand.obj and then could not find
    # apps\apps.c, two rules a few lines apart in one file -- so quoting, line
    # endings, tabs, the working directory and the source tree are all shared
    # by a case that works and a case that does not, and none of them can be
    # the difference. A window shows both; the matching lines show one.
    n="$(grep -n -F "$want" "$mk" 2>/dev/null | head -1 | cut -d: -f1)"
    [ -n "$n" ] || return 0
    from=$(( n > 14 ? n - 14 : 1 ))
    echo >&2
    echo "--- lines $from to $((n + 3)), so the rule before it is visible ---" >&2
    sed -n "${from},$((n + 3))p" "$mk" | sed 's/\t/<TAB>/g' | cat -n |
        awk -v o="$from" '{ $1 = $1 + o - 1; print "    " $0 }' >&2

    # And the file itself. A dependency nmake cannot make is either a rule it
    # misread or a file that is not there, and those want opposite fixes.
    f="$(printf '%s' "$want" | tr '\\' '/')"
    echo >&2
    echo "--- $name's $f ---" >&2
    ls -l "$OUT/core/third_party/work/$name/$f" 2>&1 | sed 's/^/    /' >&2
}

# The log the failure named, and only that one.
#
# The first version of this tailed the two newest *.log under third_party,
# which is a proxy and a bad one: a recipe that fails without writing a log --
# OpenSSL hands its output back through run_command instead -- leaves the
# newest files belonging to whatever succeeded before it. It printed forty
# lines of a component that had worked, labelled as the failure.
#
# So read the path out of what cmake actually said. A recipe that names a log
# gets it tailed; one that does not has already printed everything it has.
named_logs() {
    for f in $(sed -n 's/.*(see \([^)]*\.log\)).*/\1/p' "$1" | sort -u); do
        # /cygdrive/d/... is how the Cygwin side of the ICU build spells it.
        case "$f" in /cygdrive/?/*) f="$(echo "$f" | sed 's|^/cygdrive/\(.\)|\1:|')" ;; esac
        [ -f "$f" ] || continue
        echo >&2
        echo "--- the last 40 lines of $f ---" >&2
        tail -40 "$f" >&2
    done
}

# stat's spelling differs between GNU and BSD, and this runs on both.
mtime() {
    stat -c %Y "$1" 2>/dev/null || stat -f %m "$1" 2>/dev/null || echo 0
}

# The Visual C++ runtime, beside the binaries that import it.
#
# Core is built against the DLL CRT (upstream's common.cmake), so every module imports
# vcruntime140.dll, vcruntime140_1.dll and msvcp140.dll -- counted off the
# built bin/ with dumpbin, and nothing else from the redistributable. The
# api-ms-win-crt-* half is the Universal CRT, which Windows 10 and later carry
# themselves. The three are Microsoft's to redistribute and this is their
# documented app-local deployment: a user who never installed the VC++
# redistributable still gets an x2t that starts. tools/ gets a copy as well,
# because Windows looks beside the executable before it looks on PATH.
copy_msvc_runtime() {
    redist="$(ls -d "$(cygpath -u "${VCToolsRedistDir:-}")"/x64/Microsoft.VC*.CRT 2>/dev/null | tail -1)"
    [ -n "$redist" ] || {
        echo "FATAL: no x64 CRT under VCToolsRedistDir=${VCToolsRedistDir:-<unset>}" >&2
        exit 1
    }
    for dll in vcruntime140.dll vcruntime140_1.dll msvcp140.dll; do
        for dir in "$OUT/core/bin" "$OUT/core/bin/tools"; do
            cp "$redist/$dll" "$dir/"
            [ -s "$dir/$dll" ] || { echo "FATAL: $dll did not reach $dir" >&2; exit 1; }
        done
    done
    echo "==> MSVC runtime from $redist"
}

cmd_build() {
    msvc_env
    setup_env
    cd "$OUT/core"

    # Ninja defaults to one job per CPU and knows nothing about memory. Inside
    # a container that is the *host's* CPU count against the container's
    # memory limit, and core's heaviest translation units want over a gigabyte
    # each -- so the build dies with cc1plus killed, twenty thousand lines
    # after the last thing anyone read.
    jobs="${CORE_BUILD_JOBS:-$(build_jobs)}"
    echo "==> cmake --build (jobs: $jobs, from $(usable_gb) GB usable)"
    if [ "$jobs" = "1" ]; then
        echo "    one at a time: this machine has little memory, so this is slow." >&2
        echo "    Swap matters more than the job count here. Measured on arm64:" >&2
        echo "    odf_writer.cpp alone peaks at 2.8 GB in one cc1plus, so a 4 GB" >&2
        echo "    box with no swap cannot build core however few jobs it runs." >&2
    fi

    # Tee'd, because a pipeline's status is tee's: the status is carried out of
    # the subshell in a file instead.
    log="$OUT/core-build.log"
    status_file="$OUT/.core-build-status"
    rm -f "$status_file"
    { cmake --build . --parallel "$jobs" 2>&1; echo $? > "$status_file"; } | tee "$log"
    status="$(cat "$status_file" 2>/dev/null || echo 1)"
    rm -f "$status_file"

    if [ "$status" != "0" ]; then
        echo "" >&2
        echo "FATAL: the core build failed. What actually broke, out of $(wc -l < "$log" | tr -d ' ') lines:" >&2
        grep -n '^FAILED: ' "$log" | head -5 | sed 's/^/    /' >&2 || :
        grep -nE 'error:|Killed signal|virtual memory exhausted|cannot allocate|No space left' \
            "$log" | head -25 | sed 's/^/    /' >&2 || :
        echo "" >&2
        echo "    full log: $log" >&2
        if grep -q 'Killed signal' "$log"; then
            # Not "use fewer jobs" when there is only one left to drop to. The
            # heaviest translation unit is 2.8 GB on its own (measured, arm64,
            # gcc 11): odf_writer.cpp #includes other .cpp files, so it is one
            # enormous unit by construction and no job count divides it.
            # Dropping the PCH saves 187 MB of that, which is not enough to
            # matter and costs the rest of the library its speed.
            echo "    cc1plus was killed: this is the OOM killer, not a code error." >&2
            if [ "$jobs" = "1" ]; then
                echo "    Already at one job, so the fix is swap, not fewer:" >&2
                echo "      sudo fallocate -l 4G /swapfile && sudo chmod 600 /swapfile" >&2
                echo "      sudo mkswap /swapfile && sudo swapon /swapfile" >&2
                echo "    Only a handful of files are this big; the rest stay in RAM." >&2
            else
                echo "      --core-jobs 1 (CORE_BUILD_JOBS, now $jobs), or add swap" >&2
            fi
        fi
        exit 1
    fi
    # The installer runs allfontsgen out of the payload, and libera-web's build
    # allthemesgen, which draws the slide themes' previews, so both have to sit
    # with the libraries they link and be relocated along with them.
    mkdir -p "$OUT/core/bin/tools"
    cp "$OUT/core/tools/allfontsgen$EXE" "$OUT/core/tools/allthemesgen$EXE" \
        "$OUT/core/bin/tools/"
    if on_windows; then copy_msvc_runtime; fi
    echo "==> relocatable check"
    relocate "$OUT/core/bin"
}

case "${1:-}" in
    fetch)     shift; cmd_fetch "$@" ;;
    configure) cmd_configure ;;
    build)     cmd_build ;;
    *) echo "usage: build.sh {fetch [repo...]|configure|build}" >&2; exit 2 ;;
esac

exit 0
}   # end of the read-it-all-first guard
