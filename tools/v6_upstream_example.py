"""Run the pinned upstream synthetic FX quickstart with narrow cash/long-flat changes."""
from pathlib import Path
import hashlib
import runpy
import sys

source = Path(sys.argv[1])
raw = source.read_bytes()
blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
if blob != "38462a654326d143415136a245fe123582da1c48":
    raise RuntimeError(f"unexpected upstream blob: {blob}")
text = raw.decode()
changes = [
    ('            if self.portfolio.is_flat(self.config.instrument_id):\n                self.sell()\n            elif self.portfolio.is_net_long(self.config.instrument_id):\n                self.close_all_positions(self.config.instrument_id)\n                self.sell()',
     '            if self.portfolio.is_net_long(self.config.instrument_id):\n                self.close_all_positions(self.config.instrument_id)'),
    ('            elif self.portfolio.is_net_short(self.config.instrument_id):\n                self.close_all_positions(self.config.instrument_id)\n                self.buy()', ''),
    ('account_type=AccountType.MARGIN,', 'account_type=AccountType.CASH,'),
    ('    base_currency=USD,\n    default_leverage=Decimal(1),', '    base_currency=None,'),
    ('trade_size=Decimal(100000),', 'trade_size=Decimal(1000),'),
]
for old, new in changes:
    if text.count(old) != 1:
        raise RuntimeError("pinned example modification did not match")
    text = text.replace(old, new)
# Preserve original source separately; changes apply only to disposable copy.
target = source.with_name("quickstart_cash_long_flat.py")
target.write_text(text, encoding="utf-8")
print(f"upstream_blob={blob}; modified_example_sha256={hashlib.sha256(target.read_bytes()).hexdigest()}", flush=True)
def offline(event, _args):
    if event in ("socket.connect", "socket.getaddrinfo"):
        raise RuntimeError("network forbidden during fixture example")
sys.addaudithook(offline)
runpy.run_path(str(target), run_name="__main__")
print("adapted_upstream_example_exit=0")
