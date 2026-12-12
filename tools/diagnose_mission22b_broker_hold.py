"""Temporary diagnostic that holds the first broker SQLite settlement."""
from threading import current_thread
from time import sleep

from tools import diagnose_mission22b as profile


class HeldBrokerSettlement(profile.ObservedConnection):
    injected = False
    is_settlement = False

    def execute(self, sql, *args, **kwargs):
        if sql.startswith("UPDATE broker_reservations"):
            self.is_settlement = True
        return super().execute(sql, *args, **kwargs)

    def __exit__(self, *args):
        if self.is_settlement and current_thread().name.startswith("terminal-broker") and not type(self).injected:
            type(self).injected = True
            profile.record("controlled_settlement_hold", seconds=5.25)
            sleep(5.25)
        return super().__exit__(*args)


profile.ObservedConnection = HeldBrokerSettlement
result = profile.main()
raise SystemExit(result if HeldBrokerSettlement.injected else 2)
