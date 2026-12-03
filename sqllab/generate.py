"""Run Gemini in the SQL environment: N tasks x K attempts, log every run.

    python generate.py --list-models
    python generate.py --tasks 18 --k 3          # pilot: measure pass rate first
    python generate.py --tasks 54 --k 4          # full run (resumes, skips done runs)

API key: GEMINI_API_KEY in the environment or in sqllab/.env (gitignored).
Every attempt is appended to results/runs_<task-set>.jsonl, PASS or FAIL. API errors
are logged with verdict "API_ERROR" and are not counted as model failures.
"""
import argparse
import json
import os
import time

from env import SQLEnv


def load_key():
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not key and os.path.exists(".env"):
        for line in open(".env", encoding="utf-8"):
            name, _, value = line.strip().partition("=")
            if name.strip() in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
                key = value.strip().strip('"').strip("'")
    if not key:
        raise SystemExit("Thiếu GEMINI_API_KEY (đặt biến môi trường hoặc ghi vào sqllab/.env)")
    return key


def call(client, model, prompt, temperature, retries=6):
    from google.genai import types
    delay = 10.0
    for i in range(retries):
        try:
            resp = client.models.generate_content(
                model=model, contents=prompt,
                config=types.GenerateContentConfig(temperature=temperature))
            return resp.text or "", None, False
        except Exception as e:  # rate limit / server errors: back off and retry
            msg = f"{type(e).__name__}: {e}"
            transient = any(s in msg for s in ("429", "RESOURCE_EXHAUSTED", "500", "503",
                                               "UNAVAILABLE", "DEADLINE", "timed out"))
            if not transient or i == retries - 1:
                return None, msg[:500], transient
            print(f"   retry in {delay:.0f}s ({msg[:80]})")
            time.sleep(delay)
            delay = min(delay * 2, 120)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gemini-3.5-flash-lite")
    ap.add_argument("--tasks", type=int, default=10)
    ap.add_argument("--k", type=int, default=3, help="attempts per task")
    ap.add_argument("--start-seed", type=int, default=0)
    ap.add_argument("--temperature", type=float, default=1.0)
    ap.add_argument("--sleep", type=float, default=4.5, help="seconds between calls (free-tier RPM)")
    ap.add_argument("--task-set", default="v3", choices=["v1", "v2", "v3"])
    ap.add_argument("--out", default=None, help="default: results/runs_<task-set>.jsonl")
    ap.add_argument("--list-models", action="store_true")
    args = ap.parse_args()

    args.out = args.out or f"results/runs_{args.task_set}.jsonl"
    from google import genai
    client = genai.Client(api_key=load_key())
    if args.list_models:
        for m in client.models.list():
            if "generateContent" in (getattr(m, "supported_actions", None) or []):
                print(m.name)
        return

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    done = set()
    if os.path.exists(args.out):
        for line in open(args.out, encoding="utf-8"):
            r = json.loads(line)
            if r["verdict"] != "API_ERROR":
                done.add((r["model"], r.get("task_set", "v1"), r["seed"], r["attempt"]))

    env = SQLEnv(args.task_set)
    n_new = n_pass = 0
    with open(args.out, "a", encoding="utf-8") as f:
        for seed in range(args.start_seed, args.start_seed + args.tasks):
            for attempt in range(args.k):
                if (args.model, args.task_set, seed, attempt) in done:
                    continue
                prompt = env.reset(seed)
                t0 = time.time()
                text, err, transient = call(client, args.model, prompt, args.temperature)
                if err and not transient:  # e.g. 404 wrong model name, 400 bad key
                    raise SystemExit(f"Lỗi không thử lại được, dừng: {err}")
                row = {"seed": seed, "attempt": attempt, "task_set": args.task_set,
                       "template": env.task["template"],
                       "model": args.model, "temperature": args.temperature,
                       "question": env.task["question"], "output": text,
                       "latency_s": round(time.time() - t0, 2),
                       "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
                if err:
                    row.update(verdict="API_ERROR", reason=err, sql=None)
                else:
                    _, _, info = env.step(text)
                    row.update(info)
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
                f.flush()
                n_new += 1
                n_pass += row["verdict"] == "PASS"
                print(f"seed {seed:3d} #{attempt} {env.task['template']:18s} "
                      f"{row['verdict']:9s} {row['reason'][:70]}")
                time.sleep(args.sleep)
    print(f"new runs: {n_new}, PASS among them: {n_pass}. Next: python filter.py")


if __name__ == "__main__":
    main()
