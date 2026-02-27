# curlstat ◈

`curlstat` is a beautiful, zero-dependency CLI tool that turns `curl` timing statistics into an intuitive, color-coded visual report. It helps developers identify bottlenecks in their network requests—whether the delay is in DNS resolution, the TCP handshake, TLS negotiation, or server-side processing.

## Features
- **Zero Dependencies**: Pure Python 3 using standard ANSI escape codes.
- **Detailed Breakdown**: Visualizes DNS, TCP, TLS, TTFB, and Transfer phases.
- **HTTP Insights**: Displays Status Codes, Content-Type, Redirect counts, and IP addresses.
- **Smart Formatting**: Automatically handles non-TLS (HTTP) requests and redirects.
- **Fast & Lightweight**: Negligible overhead, perfect for piping in CI/CD or local debugging.

---

## Installation

### Via pip (Recommended)
Install globally or in your current environment:
```bash
pip install .
```
This adds the `curlstat` command to your PATH.

---

## Usage

### 1. The Standard Way (Using a format file)
First, generate the required `curl` write-out format file:
```bash
curlstat --print-format > curl-format.txt
```

Then, use it with any `curl` request:
```bash
curl -w @curl-format.txt -o /dev/null -s https://example.com | curlstat
```

### 2. The One-Liner (Bash/Zsh)
If you don't want to save a file, you can use process substitution:
```bash
curl -w @<(curlstat --print-format) -o /dev/null -s https://example.com | curlstat
```

### 3. Demo Mode
See the tool in action without hitting a network:
```bash
curlstat --demo
```

---

## Understanding the Metrics

| Phase | Description | What a high value means |
| :--- | :--- | :--- |
| **DNS** | Domain Name Resolution | DNS server is slow or network routing issues. |
| **TCP** | Connection Handshake | Network latency/distance between you and the server. |
| **TLS** | SSL/TLS Handshake | Overhead from encryption negotiation. |
| **TTFB** | Time to First Byte | **The Server processing time.** Your API/Database is slow. |
| **XFER** | Data Transfer | Large payload size or throttled bandwidth. |

---

## Development & Best Practices

This tool follows **2025 Python Best Practices**:
- **Clarity over Brevity**: Clean, verb-based function naming.
- **Cohesion**: Logic is grouped into Data Models, UI Primitives, and Orchestration.
- **Type Safety**: Fully type-hinted for better maintainability.
- **Maintainability**: Modular UI components for easy layout adjustments.

---

## License
MIT License. Created by Monarch Labs.
