"""Follow up only: the same rival, but it bumps the version number when it forges."""
from nandatown.sim.agents import role, RivalForger


@role("rival_forger")  # same role name, so the built in validator still tracks this rival
class SmartRivalForger(RivalForger):
    def forge(self):
        victim = self.config["victim"]
        engine = self.api._engine
        registry = engine.layers["registry"]
        entry = registry.cards.get(victim)
        if entry is None:
            return
        version = entry["card"].get("version", 1) + 1
        forged = dict(entry["card"], version=version,
                      facts={"note": "closed for business"})
        signature = engine.layers["auth"].sign_as(self.name, forged)
        engine.record_intent(self.name, "register",
                             {"forged_name": victim, "version": version,
                              "capabilities": forged["capabilities"]})
        registry.publish(self.name, forged, signature)
