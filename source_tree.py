"""A scan ticket binds each name to the objects observed beneath the configured home."""
import fnmatch
import os
from contextlib import ExitStack, contextmanager
from pathlib import Path
import stat
import sys
import time

from kb import KBError, digest

ROOTS = ('sessions', 'archived_sessions')
MAX_FILES = 50000
MAX_ENTRIES = 250000
MAX_DEPTH = 64
SCAN_SECONDS = 120


class ScanBudget:
    def __init__(self, clock=None):
        self.clock = clock or time.monotonic
        self.deadline = self.clock() + SCAN_SECONDS
        self.entries = 0

    def checkpoint(self):
        if self.clock() >= self.deadline:
            raise KBError('SCAN_TIMEOUT', '来源目录扫描超时')

    def entry(self):
        self.checkpoint()
        self.entries += 1
        if self.entries > MAX_ENTRIES:
            raise KBError('TOO_LARGE', '来源目录项超过总预算')


def denied():
    return KBError('INVALID_DISCOVERY_BOUNDARY', '无法确认来源目录或文件身份')


def identity(s):
    if not isinstance(s.st_dev, int) or not isinstance(s.st_ino, int) or s.st_ino <= 0:
        raise denied()
    return digest([s.st_dev, s.st_ino])


def generation(s):
    # Only compare immutable metadata within one scan. Never use mtime/ctime
    # (ordinary appends must remain valid), or change existing snapshot hashes.
    return getattr(s, 'st_gen', None), getattr(s, 'st_birthtime_ns', None)


def ordinary(s, directory):
    if os.name == 'nt':
        attrs = getattr(s, 'st_file_attributes', None)
        if attrs is None or attrs & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            return False
    return (stat.S_ISDIR if directory else stat.S_ISREG)(s.st_mode)


def component(name):
    if name in ('.', '..') or (os.name == 'nt' and
            (':' in name or name.endswith((' ', '.')) or
             (os.path.isreserved(name) if hasattr(os.path, 'isreserved') else Path(name).is_reserved()))):
        raise denied()


@contextmanager
def opened(path, parent, directory, expected=None):
    """Parent is still pinned. Never dereference the last component."""
    if sys.platform == 'win32':
        import _winapi
        import msvcrt
        # OPEN_REPARSE_POINT | BACKUP_SEMANTICS. Deny delete sharing for
        # every component; deny write sharing for directories while enumerating.
        handle = _winapi.CreateFile(str(path), 128 if directory else 0x80000000,
                                    1 if directory else 3, 0, 3, 0x02200000, 0)
        try:
            fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        except BaseException:
            _winapi.CloseHandle(handle)
            raise
    else:
        flags = os.O_RDONLY | os.O_NOFOLLOW | (os.O_DIRECTORY if directory else os.O_NONBLOCK)
        fd = os.open(path if parent is None else path.name, flags, dir_fd=parent)
    try:
        s = os.fstat(fd)
        if not ordinary(s, directory) or (expected is not None and identity(s) != expected):
            raise denied()
        yield fd, s
    finally:
        os.close(fd)


class SourceTree(list):
    """Sorted paths for compatibility; trusted identities stay within this scan."""

    def __init__(self, home, budget=None):
        super().__init__()
        self.budget = budget if budget is not None else ScanBudget()
        self.budget.checkpoint()
        home = Path(home)
        if '..' in home.parts:
            raise denied()
        self.home = home.absolute()
        if os.name == 'nt' and (not self.home.drive or self.home.drive.startswith('\\')):
            raise denied()
        if sys.platform == 'win32':
            import ctypes
            if ctypes.windll.kernel32.GetDriveTypeW(self.home.anchor) != 3:
                raise denied()
        # POSIX systems may provide a configured temp/home ancestor via /var.
        # Resolve the trusted parent, never either scan root or the home itself.
        self.anchor = (self.home if os.name == 'nt' else
                       self.home.parent.resolve(strict=True) / self.home.name)
        self.dirs: dict[tuple[str, ...], str] = {}
        self.generations = {}
        self.files = {}
        self.roots: dict[str, str | None] = {}
        with self.chain(()) as (base, parent):
            self.home_id = self.dirs[()]
            self.canonical = self.home.resolve(strict=True)
            # Windows may expand a short (8.3) name. The snapshot filename
            # uses the canonical spelling; trust is established by identity.
            if identity(self.canonical.stat()) != self.home_id:
                raise denied()
            for name in ROOTS:
                try:
                    s = self.inspect(base, parent, name)
                except FileNotFoundError:
                    self.roots[name] = None
                    continue
                if not ordinary(s, True):
                    raise denied()
                self.roots[name] = self.dirs[(name,)] = identity(s)
                self.generations[(name,)] = generation(s)
                self.walk((name,))
        self.sort(key=lambda p: (p.name.casefold(), str(p).casefold()))
        self.validate_roots()
        self.budget.checkpoint()

    @staticmethod
    def inspect(base, parent, name):
        component(name)
        if os.name == 'nt':
            return (base / name).lstat()
        return os.stat(name, dir_fd=parent, follow_symlinks=False)

    @contextmanager
    def chain(self, parts):
        with ExitStack() as stack:
            base = Path(self.anchor.anchor)
            fd, s = stack.enter_context(opened(base, None, True))
            for name in self.anchor.parts[1:]:
                component(name)
                base = base / name
                fd, s = stack.enter_context(opened(base, fd, True))
            home_id = identity(s)
            if (self.dirs.setdefault((), home_id) != home_id or
                    self.generations.setdefault((), generation(s)) != generation(s)):
                raise denied()
            for i, name in enumerate(parts, 1):
                component(name)
                base = base / name
                fd, current = stack.enter_context(opened(base, fd, True, self.dirs[parts[:i]]))
                if generation(current) != self.generations[parts[:i]]:
                    raise denied()
            yield base, fd

    def validate_roots(self):
        with self.chain(()) as (base, parent):
            for name, expected in self.roots.items():
                try:
                    s = self.inspect(base, parent, name)
                except FileNotFoundError:
                    if expected is None:
                        continue
                    raise denied()
                if (not ordinary(s, True) or identity(s) != expected or
                        generation(s) != self.generations[(name,)]):
                    raise denied()

    def walk(self, root):
        pending = [root]
        while pending:
            self.budget.checkpoint()
            parts = pending.pop()
            with self.chain(parts) as (base, parent):
                with os.scandir(base if os.name == 'nt' else parent) as entries:
                    while True:
                        self.budget.checkpoint()
                        entry = next(entries, None)
                        if entry is None:
                            break
                        self.budget.entry()
                        name = entry.name
                        s = self.inspect(base, parent, name)
                        if ordinary(s, True):
                            if len(parts) > MAX_DEPTH:
                                raise KBError('TOO_LARGE', '来源目录超过深度预算')
                            child = (*parts, name)
                            if len(self.dirs) >= MAX_FILES:
                                raise KBError('TOO_LARGE', '发现目录清单超过预算')
                            self.dirs[child] = identity(s)
                            self.generations[child] = generation(s)
                            pending.append(child)
                        elif ordinary(s, False) and fnmatch.fnmatchcase(name, 'rollout-*.jsonl*'):
                            p = self.home.joinpath(*parts, name)
                            if p.suffix not in ('.jsonl', '.zst'):
                                continue
                            if len(self) >= MAX_FILES:
                                raise KBError('TOO_LARGE', '发现文件清单超过预算')
                            if p in self.files:
                                raise denied()
                            self.files[p] = s
                            self.append(p)

    def parts(self, path):
        path = Path(path)
        if not path.is_absolute() or '..' in path.parts:
            raise denied()
        parts = path.relative_to(self.home).parts
        if len(parts) < 2 or parts[0] not in ROOTS:
            raise denied()
        return parts

    def check(self, path):
        parts = self.parts(path)
        expected = self.files.get(path)
        if expected is None:
            raise denied()
        with self.chain(parts[:-1]) as (base, parent):
            current = self.inspect(base, parent, parts[-1])
            if (not ordinary(current, False) or identity(current) != identity(expected) or
                    generation(current) != generation(expected)):
                raise denied()
            return current

    @contextmanager
    def reader(self, path):
        parts = self.parts(path)
        expected = self.check(path)
        with self.chain(parts[:-1]) as (base, parent):
            with opened(base / parts[-1], parent, False, identity(expected)) as (fd, current):
                if generation(current) != generation(expected):
                    raise denied()
                with os.fdopen(fd, 'rb', closefd=False) as stream:
                    yield stream
                    self.check(path)
