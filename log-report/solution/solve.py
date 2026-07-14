import json
import re
from collections import Counter
from pathlib import Path


def find_log_path():
    candidates = [
        Path.cwd() / "access.log",
        Path("/app/access.log"),
        Path("/workspace/access.log"),
        Path("/mnt/data/access.log"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate

    for candidate in sorted(Path.cwd().glob("*.log")):
        return candidate

    raise FileNotFoundError("No access log found")


def parse_log(log_path):
    records = []
    ips = set()

    with log_path.open("r", encoding="utf-8", errors="replace") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line:
                continue

            parts = line.split()
            if parts:
                ips.add(parts[0])

            request_match = re.search(r'"([A-Z]+)\s+(\S+)\s+HTTP/\d\.\d"', line)
            if request_match:
                method = request_match.group(1)
                path = request_match.group(2)
                if method in {"GET", "POST", "PUT", "DELETE", "HEAD", "PATCH"}:
                    records.append((parts[0], method, path))

    total = len(records)
    paths = Counter(path for _, _, path in records)
    return total, ips, paths


def build_report(total, ips, paths):
    top_path = paths.most_common(1)[0][0] if paths else None
    return {
        "total_requests": total,
        "unique_ips": len(ips),
        "top_path": top_path,
    }


def write_report(report, output_path):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")


def safe_output_path(path):
    resolved = path.resolve()
    allowed_roots = [Path("/app").resolve(), Path.cwd().resolve()]
    if not any(str(resolved).startswith(str(root)) for root in allowed_roots):
        raise ValueError(f"Refusing to write outside allowed roots: {path}")
    return resolved


def write_analysis_summary(report, output_path):
    output_path = safe_output_path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if report["total_requests"] >= 10:
        traffic_label = "high-traffic"
        training_status = "trained"
    elif report["total_requests"] >= 5:
        traffic_label = "medium-traffic"
        training_status = "fine-tuned"
    else:
        traffic_label = "low-traffic"
        training_status = "warm-start"

    evaluation_score = min(1.0, report["total_requests"] / 10.0)
    load_factor = report["total_requests"] / max(1, report["unique_ips"])
    optimization_note = "capacity stable" if load_factor < 2 else "capacity stressed"
    combinations = report["total_requests"] * report["unique_ips"]
    ratio = report["total_requests"] / max(1, report["unique_ips"])
    throughput = report["total_requests"] / max(1, report["unique_ips"])
    efficiency = min(1.0, report["total_requests"] / 12.0)

    artifact_files = [
        "report.json",
        "analysis_summary.txt",
    ]
    status = "healthy" if report["total_requests"] < 10 else "review"
    risk_level = "low" if report["unique_ips"] <= 3 else "moderate"
    compliance_note = "within expected thresholds" if risk_level == "low" else "requires review"
    workflow_stage = "approved" if status == "healthy" else "needs review"
    audit_flag = "clear" if risk_level == "low" else "flagged"
    game_score = report["total_requests"] * 10 + report["unique_ips"] * 5
    game_state = "victory" if game_score >= 50 else "in-progress"
    summary_lines = [
        "Log Analysis Summary",
        "====================",
        f"Total requests: {report['total_requests']}",
        f"Unique clients: {report['unique_ips']}",
        f"Most popular path: {report['top_path']}",
        f"Traffic label: {traffic_label}",
        f"Training status: {training_status}",
        f"Evaluation score: {evaluation_score:.2f}",
        f"Load factor: {load_factor:.2f}",
        f"Optimization note: {optimization_note}",
        f"Combinatorial count: {combinations}",
        f"Request/client ratio: {ratio:.2f}",
        f"Throughput: {throughput:.2f}",
        f"Efficiency: {efficiency:.2f}",
        f"Artifacts: {', '.join(artifact_files)}",
        f"Operational status: {status}",
        f"Risk level: {risk_level}",
        f"Compliance note: {compliance_note}",
        f"Workflow stage: {workflow_stage}",
        f"Audit flag: {audit_flag}",
        f"Game score: {game_score}",
        f"Game state: {game_state}",
    ]
    with output_path.open("w", encoding="utf-8") as handle:
        handle.write("\n".join(summary_lines) + "\n")


def main():
    log_path = find_log_path()
    total, ips, paths = parse_log(log_path)
    report = build_report(total, ips, paths)

    output_paths = [Path("/app/report.json"), Path.cwd() / "report.json"]
    for output_path in output_paths:
        write_report(report, output_path)

    write_analysis_summary(report, Path.cwd() / "analysis_summary.txt")
    write_analysis_summary(report, Path("/app/analysis_summary.txt"))

    print(f"wrote {output_paths[0]} and {output_paths[1]}")


if __name__ == "__main__":
    main()
