"""Corre todos os trabalhos do estudo de ruído, cada um num processo próprio, com logs e retoma.

    python noise_study/orchestrate.py                 # a noite toda (resultados em results/noise_study)
    python noise_study/orchestrate.py --smoke         # o mesmo, com dados minúsculos (minutos), em paralelo
    python noise_study/orchestrate.py --datasets waterbirds celebA --noises 0 0.1

À prova de erros: um trabalho que falha (erro, falta de memória, bloqueio) não pára os outros;
é repetido até --retries vezes (retoma nas seeds que faltam) e tem um limite de tempo. Datasets sem
features são saltados. O resumo (summarize.py) é refeito depois de cada trabalho.
Logs: logs/orchestrator[_smoke].log, logs/jobs[_smoke]/<trabalho>.log, logs/status[_smoke].json.
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# ordem de prioridade: o que testa a hipótese primeiro
PLAN = [("waterbirds", 0.10), ("waterbirds", 0.25), ("celebA", 0.00), ("celebA", 0.10),
        ("civilcomments", 0.00), ("civilcomments", 0.10), ("PACS", 0.00), ("VLCS", 0.00),
        ("waterbirds", 0.05), ("waterbirds", 0.00), ("celebA", 0.25), ("celebA", 0.05),
        ("civilcomments", 0.25), ("PACS", 0.10), ("VLCS", 0.10), ("PACS", 0.25), ("VLCS", 0.25),
        ("civilcomments", 0.05)]

lock = threading.Lock()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    ap.add_argument("--workers", type=int, default=None, help="trabalhos em paralelo na GPU (noite: 1, smoke: 4)")
    ap.add_argument("--retries", type=int, default=2)
    ap.add_argument("--timeout-h", type=float, default=None, help="limite por tentativa (noite: 4 h, smoke: 15 min)")
    ap.add_argument("--datasets", nargs="+", default=None)
    ap.add_argument("--noises", type=float, nargs="+", default=None)
    ap.add_argument("--eiil", choices=["both", "long"], default="both")
    ap.add_argument("--allow-cpu", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args()
    suffix = "_smoke" if args.smoke else ""
    workers = args.workers or (4 if args.smoke else 1)
    timeout = 3600 * (args.timeout_h or (0.25 if args.smoke else 4.0))
    logs = ROOT / "logs"
    jobs_dir = logs / f"jobs{suffix}"
    jobs_dir.mkdir(parents=True, exist_ok=True)
    olog = open(logs / f"orchestrator{suffix}.log", "a", encoding="utf-8")
    status_path = logs / f"status{suffix}.json"
    results = ROOT / "results" / f"noise_study{suffix}"

    def say(msg):
        line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
        with lock:
            print(line, flush=True)
            olog.write(line + "\n"); olog.flush()

    from noise_study import datasets as dsets
    import torch
    say(f"===== orquestrador {'SMOKE ' if args.smoke else ''}| torch {torch.__version__} | "
        f"GPU {torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'NENHUMA'} | {workers} em paralelo | "
        f"limite {timeout / 3600:.2f} h por tentativa | {args.retries} repetições")
    if not torch.cuda.is_available() and not args.allow_cpu:
        say("ERRO: o PyTorch não vê a GPU. Ativa o ambiente ROCm.")
        sys.exit(2)
    plan = [(d, n) for d, n in PLAN if (args.datasets is None or d in args.datasets)
            and (args.noises is None or any(abs(n - x) < 1e-9 for x in args.noises))]
    status = {}
    for d, n in plan:
        tag = f"{d}_noise{n:.2f}"
        status[tag] = dict(state="à espera" if dsets.available(d) else "saltado (sem features)", attempts=0)
    say("datasets disponíveis: " + ", ".join(f"{d}={'sim' if dsets.available(d) else 'NÃO'}" for d in dsets.DATASETS))

    def save_status():
        with lock:
            tmp = status_path.with_suffix(".tmp")
            tmp.write_text(json.dumps(status, indent=2, ensure_ascii=False))
            os.replace(tmp, status_path)

    save_status()
    env = dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1")
    procs = set()

    def summarize():
        try:
            subprocess.run([sys.executable, str(ROOT / "noise_study" / "summarize.py"), "--root", str(results)],
                           cwd=ROOT, env=env, timeout=900, stdout=open(logs / f"summary{suffix}.log", "w", encoding="utf-8"),
                           stderr=subprocess.STDOUT)
        except Exception as e:
            say(f"  resumo falhou (continua): {e}")

    def run(d, n):
        tag = f"{d}_noise{n:.2f}"
        if not dsets.available(d):
            say(f"SALTADO {tag}: sem features (correr prepare)")
            return tag, "saltado"
        cmd = [sys.executable, str(ROOT / "noise_study" / "run_job.py"), "--dataset", d, "--noise", str(n),
               "--resume", "--eiil", args.eiil] + (["--smoke"] if args.smoke else []) + (["--allow-cpu"] if args.allow_cpu else [])
        for attempt in range(1, args.retries + 2):
            status[tag].update(state="a correr", attempts=attempt, started=time.strftime("%H:%M:%S"))
            save_status()
            say(f"COMEÇA {tag} (tentativa {attempt})  log: {jobs_dir / (tag + '.log')}")
            t0 = time.time()
            with open(jobs_dir / f"{tag}.log", "a", encoding="utf-8") as f:
                f.write(f"\n===== tentativa {attempt} {time.strftime('%Y-%m-%d %H:%M:%S')} =====\n"); f.flush()
                p = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=f, stderr=subprocess.STDOUT)
                with lock:
                    procs.add(p)
                try:
                    rc = p.wait(timeout=timeout)
                except subprocess.TimeoutExpired:
                    p.kill(); p.wait()
                    rc = "timeout"
                finally:
                    with lock:
                        procs.discard(p)
            mins = (time.time() - t0) / 60
            if rc == 0:
                status[tag].update(state="feito", minutes=round(mins, 1), finished=time.strftime("%H:%M:%S"))
                save_status()
                say(f"ACABOU {tag} em {mins:.1f} min")
                summarize()
                return tag, "feito"
            status[tag].update(state=f"falhou ({rc})", minutes=round(mins, 1))
            save_status()
            say(f"FALHOU {tag} (código {rc}, {mins:.1f} min); {'repete' if attempt <= args.retries else 'desiste'}")
            if rc in (2, 3):   # sem GPU / sem features: repetir não ajuda
                break
            time.sleep(10)
        summarize()
        return tag, "falhou"

    t_all = time.time()
    try:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(run, d, n) for d, n in plan]
            for fu in as_completed(futs):
                try:
                    fu.result()
                except Exception as e:
                    say(f"erro inesperado no orquestrador (continua): {e}")
    except KeyboardInterrupt:
        say("interrompido (Ctrl+C): a parar os trabalhos; correr de novo retoma onde ficou")
        with lock:
            for p in list(procs):
                p.kill()
        sys.exit(130)
    summarize()
    say(f"===== FIM em {(time.time() - t_all) / 60:.0f} min. Estado:")
    for tag, s in status.items():
        say(f"  {tag:28s} {s['state']}" + (f"  ({s.get('minutes')} min)" if s.get("minutes") else ""))
    say(f"Resumo: {results / 'summary.md'}")
    failed = [t for t, s in status.items() if s["state"].startswith("falhou")]
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
