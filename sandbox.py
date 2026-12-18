import wasmtime as w
import json
import functools
from pathlib import Path


@functools.lru_cache
def runtime():
    c = w.Config()
    c.consume_fuel = True
    c.cranelift_opt_level = "none"
    c.cache = True
    e = w.Engine(c)
    return e, w.Module.from_file(e, "runtime/python.wasm")


def run(code, *, fuel=2_000_000_000):
    e, module = runtime()
    out, err = bytearray(), bytearray()

    def sink(buf):
        def write(data):
            buf.extend(data[: max(0, 65536 - len(buf))])
            return len(data)

        return write

    cfg = w.WasiConfig()
    cfg.argv = ["python", "-B", "-S", "-c", code]
    cfg.env = [("PYTHONHOME", "/usr/local"), ("PYTHONHASHSEED", "0")]
    cfg.preopen_dir(str(Path("runtime/lib").resolve()), "/usr/local/lib", False)
    cfg.stdout_custom = sink(out)
    cfg.stderr_custom = sink(err)
    with w.Store(e) as s, w.Linker(e) as linker:
        s.set_limits(memory_size=128 * 1024**2)
        s.set_fuel(fuel)
        s.set_wasi(cfg)
        linker.define_wasi()
        try:
            inst = linker.instantiate(s, module)
            inst.exports(s)["_start"](s)
        except (w.Trap, w.WasmtimeError) as exc:
            raise RuntimeError(
                err.decode(errors="replace")[-500:] or str(exc)[-200:]
            ) from None
    return out.decode()


def check(src, fn, cases, *, fuel=2_000_000_000):
    code = f"""import json
ns={{}}
exec({src!r},ns)
for args in {[x[0] for x in cases]!r}:
    try:
        result=json.dumps(['ok',ns[{fn!r}](*args)],allow_nan=False)
    except Exception as e:
        result=json.dumps(['error',type(e).__name__])
    print(result,flush=True)
"""
    rows = [json.loads(x) for x in run(code, fuel=fuel).splitlines()]
    if len(rows) != len(cases):
        raise ValueError("Unexpected output count")
    return [
        dict(ok=status == "ok" and value == expected, actual=value, status=status)
        for (status, value), (_, expected) in zip(rows, cases)
    ]
