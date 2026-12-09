# License and redistribution inventory

The original AzworxQuant project has no owner-approved release license. Apache-2.0 is a candidate for original code if the owner wants a permissive license with an express patent grant. MIT is a shorter permissive option. Neither has been applied. Confirm contribution and fixture rights and obtain the owner's explicit selection before redistribution.

| Component or source | License or terms in available evidence | Distribution treatment |
| --- | --- | --- |
| CPython and its SQLite integration | PSF-2.0 family for Python, SQLite public domain per upstream | Use runner/runtime installation. Executables are excluded. |
| FastAPI, Pydantic, pydantic-core, annotated-doc, annotated-types, anyio, h11, pyee, typing-inspection | MIT in the Linux test wheel metadata | Installed from hash-pinned requirements. Include applicable notices for binary redistribution. |
| Starlette, Click, Uvicorn, idna, networkx, psutil, websockets | BSD-3-Clause in Linux test wheel metadata | Install as dependencies. Preserve notices and disclaimers when distributing them. |
| typing-extensions and greenlet | PSF-2.0 and MIT AND PSF-2.0 respectively in test metadata | External test dependencies. Preserve applicable notices. |
| OpenTelemetry API and Playwright | Apache-2.0 metadata | External dependencies. Browser binaries have separate notices and are excluded. |
| DuckDB 1.4.4, Polars and polars-runtime-32 2.2.0 | MIT metadata | External analytics dependencies. Native and bundled transitive licensing needs review before binary redistribution. |
| Windows tzdata 2026.6 | Apache-2.0 in prior reviewed wheel metadata | Windows-only dependency. Linux verification does not exercise the wheel. |
| Lightweight Charts 5.3.0 | Apache-2.0. Distribution license and runtime chart bytes are hash-verified by CI. | Fetched at test time. Retain upstream attribution, license, and any required NOTICE if distributing the bundle. |
| NautilusTrader 1.231.0 and RC10 candidates | LGPL-3.0 family. Upstream notice and linkage obligations require review for any distribution. | No wheel, native engine or source mirror included. Existing candidate records also identify a locked transitive advisory. |
| SMC, CCXT, and LEAN | MIT noted for SMC and CCXT. LEAN is reference-only and not independently reverified in this audit. | Framework sources and wheels excluded. Keep upstream attribution on retained implementation references. |
| Chronos-Bolt, Chronos-2/3, TimesFM, Kronos and Qwen GGUF | Prior model-card inventory records Apache-2.0 for several Chronos and TimesFM revisions and MIT for published Kronos revisions. Artifact-specific terms and training-data rights require separate review. | No model weights, caches, artifacts, datasets or tokenizer binaries included. |
| 9Router, OpenCode and other external providers | Provider-specific licensing and service terms. Access terms are not redistribution rights. | Endpoint adapters only. No server package, credentials or response archives included. |
| HistData XAU/USD, Binance Vision, BLS captures and other market/research inputs | Source rights and terms must be reviewed per dataset and proposed use. Public access alone does not grant release rights. | Historical files, captures and operational evidence excluded. The candidate uses the seven checked-in synthetic fixture files only. |

This is a source-release inventory. Optional engine, forecasting and macro lockfiles are retained as version references. Their full transitive license, model and native binary review is pending. Review obligations again for a future wheel, desktop bundle, container or hosted service.
