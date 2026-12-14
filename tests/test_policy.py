import unittest

from orbitguard.policy import PaymentRequest, Policy, evaluate

DEST = "GDESTINATIONEXAMPLEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
OTHER = "GOTHEREXAMPLEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"


class PolicyTest(unittest.TestCase):
    def setUp(self):
        self.policy = Policy(per_tx_cap_xlm=25, daily_cap_xlm=100, allowlist={DEST})

    def req(self, **kw):
        base = dict(destination=DEST, amount_xlm=10, invoice_id="inv-1")
        base.update(kw)
        return PaymentRequest(**base)

    def test_approved(self):
        d = evaluate(self.policy, self.req(), 0, set())
        self.assertTrue(d.approved, d.reasons)

    def test_per_tx_cap(self):
        d = evaluate(self.policy, self.req(amount_xlm=26), 0, set())
        self.assertFalse(d.approved)

    def test_daily_cap(self):
        d = evaluate(self.policy, self.req(amount_xlm=20), 90, set())
        self.assertFalse(d.approved)

    def test_allowlist(self):
        d = evaluate(self.policy, self.req(destination=OTHER), 0, set())
        self.assertFalse(d.approved)

    def test_duplicate_invoice(self):
        r = self.req()
        d = evaluate(self.policy, r, 0, {r.invoice_hash})
        self.assertFalse(d.approved)

    def test_missing_invoice(self):
        d = evaluate(self.policy, self.req(invoice_id=""), 0, set())
        self.assertFalse(d.approved)


if __name__ == "__main__":
    unittest.main()
