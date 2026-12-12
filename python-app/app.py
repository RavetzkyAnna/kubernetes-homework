import os
import time
import math
import socket
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from flask import Flask, jsonify, request

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
APP_VERSION = os.getenv("APP_VERSION", "2.0")
APP_MESSAGE = os.getenv("APP_MESSAGE", "Hello from Python v2.0 - Rolling Update!")


def calculate_primes(duration_seconds: float) -> int:
    """CPU-intenzív prímszámkeresés a megadott másodpercig (max. 15 mp)."""
    duration_seconds = max(0.1, min(float(duration_seconds), 15.0))
    end_time = time.time() + duration_seconds
    count = 0
    num = 2
    while time.time() < end_time:
        is_prime = True
        limit = int(math.isqrt(num))
        for i in range(2, limit + 1):
            if num % i == 0:
                is_prime = False
                break
        if is_prime:
            count += 1
        num += 1
    return count


@app.route("/api/message", methods=["GET"])
def api_message():
    return jsonify({
        "message": APP_MESSAGE,
        "application": "Kubernetes homework",
        "student": "Ravetzky Anna (X5NK3P)"
    })


@app.route("/api/info", methods=["GET"])
def api_info():
    return jsonify({
        "hostname": socket.gethostname(),
        "version": APP_VERSION
    })


@app.route("/api/compute", methods=["GET"])
def api_compute():
    try:
        req_seconds = float(request.args.get("seconds", 2))
    except ValueError:
        req_seconds = 2.0

    bounded_seconds = max(0.1, min(req_seconds, 15.0))
    start = time.time()
    prime_count = calculate_primes(bounded_seconds)
    elapsed = round(time.time() - start, 2)

    return jsonify({
        "hostname": socket.gethostname(),
        "execution_time": elapsed,
        "calculation": "prime numbers",
        "result": prime_count
    })


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy", "hostname": socket.gethostname()}), 200


def send_single_request(backend_url: str, compute_duration: int):
    target = f"{backend_url.rstrip('/')}/api/compute"
    try:
        resp = requests.get(target, params={"seconds": compute_duration}, timeout=25)
        resp.raise_for_status()
        data = resp.json()
        return f"OK -> host={data.get('hostname')} time={data.get('execution_time')}s primes={data.get('result')}"
    except Exception as exc:
        return f"ERROR -> {exc}"


def run_load_generator():
    backend_url = os.getenv("BACKEND_URL", "http://python-backend:5001")
    request_interval = float(os.getenv("REQUEST_INTERVAL", "1"))
    compute_duration = int(os.getenv("COMPUTE_DURATION", "5"))
    concurrent_requests = int(os.getenv("CONCURRENT_REQUESTS", "3"))

    logger.info(
        "Load-generator indítása: BACKEND_URL=%s, INTERVAL=%ss, DURATION=%ss, CONCURRENCY=%s",
        backend_url, request_interval, compute_duration, concurrent_requests
    )

    with ThreadPoolExecutor(max_workers=max(1, concurrent_requests)) as executor:
        while True:
            batch_start = time.time()
            futures = [
                executor.submit(send_single_request, backend_url, compute_duration)
                for _ in range(concurrent_requests)
            ]
            for future in as_completed(futures):
                logger.info(future.result())
            logger.info("Batch kész (%.2fs). Várakozás %ss...", time.time() - batch_start, request_interval)
            time.sleep(request_interval)


if __name__ == "__main__":
    mode = os.getenv("APP_MODE", "server").strip().lower()
    if mode == "load-generator":
        run_load_generator()
    else:
        logger.info("Flask API szerver indítása a 0.0.0.0:5000 címen (verzió: %s)...", APP_VERSION)
        app.run(host="0.0.0.0", port=5000)
