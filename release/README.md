# AzworxQuant V6.1 source review candidate

This candidate contains source code and synthetic fixtures for offline research. It is intended for owner review before any public release. Authorization to redistribute the original project is pending.

Historical data, credentials, model weights, vendored binaries, prior research logs and Git history are excluded. Use the reference engine and synthetic fixtures. Historical admission remains gated. Mission 27B real-provider acceptance is pending.

Use Python 3.13. The core package uses the Python standard library.

```sh
python -m azworxquant doctor
python -m azworxquant replay fixtures/synthetic_btc_idr_1h.jsonl
python -m unittest discover -s tests -v
```

Optional dependencies for browser regression are hash-pinned. The hosted Linux and Windows workflow illustrates the synthetic verification setup, including chart asset integrity checks. It does not enable external providers. Keep local configuration, credentials, data and generated output outside the checkout. See [redistribution inventory](THIRD_PARTY.md) and [security scope](SECURITY.md).
