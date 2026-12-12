"""Net balances and the greedy settlement that clears them.

All arithmetic runs in integer paise: a payer is credited the full bill, then
every participant is debited one share. Shares divide whole rupees and hand
each leftover rupee to the next earlier name; the leftover paise rides on the
payer's own share so the ledger always closes at exactly zero.
"""

from app.currency_utils import money, to_paise


def split_paise(total: int, participants: list[str], payer: str) -> list[int]:
    """Return each participant's share in paise, in the order listed.

    Whole rupees are divided evenly; each leftover rupee goes to the next
    earlier name, so 100.00 across [Dev, Rhea, Asha] splits 34, 33, 33. Any
    leftover paise is added to the payer's first occurrence (or the first
    participant if the payer is not splitting) so "100.50" still balances.
    """
    rupees, paise = divmod(total, 100)
    base, leftover = divmod(rupees, len(participants))
    shares = [(base + 1 if i < leftover else base) * 100 for i in range(len(participants))]
    if paise:
        payer_at = participants.index(payer) if payer in participants else 0
        shares[payer_at] += paise
    return shares


def _bump(balances: dict[str, int], name: str, delta: int) -> None:
    balances[name] = balances.get(name, 0) + delta


def balances_for(expenses: list[dict], members: list[str]) -> dict[str, int]:
    """Net paise per person: positive means owed, negative means owing.

    Balances follow the group roster order; anyone not on the roster (an
    unknown participant) is appended in the order first seen.
    """
    balances: dict[str, int] = {member: 0 for member in members}
    for expense in expenses:
        total = to_paise(expense["amount"])
        participants = expense["participants"] or list(members)
        _bump(balances, expense["payer"], total)
        shares = split_paise(total, participants, expense["payer"])
        for person, share in zip(participants, shares):
            _bump(balances, person, -share)
    return balances


def settle(expenses: list[dict], members: list[str]) -> list[dict]:
    """Clear the ledger with the fewest greedy transfers, roster order first.

    Debtors and creditors are taken in the order balances_for yields them, and
    each transfer pays the smaller of the remaining debt and credit.
    """
    balances = balances_for(expenses, members)
    debtors = [[name, -net] for name, net in balances.items() if net < 0]
    creditors = [[name, net] for name, net in balances.items() if net > 0]
    transfers: list[dict] = []
    i = j = 0
    while i < len(debtors) and j < len(creditors):
        paid = min(debtors[i][1], creditors[j][1])
        transfers.append({"from": debtors[i][0], "to": creditors[j][0], "amount": money(paid)})
        debtors[i][1] -= paid
        creditors[j][1] -= paid
        if debtors[i][1] == 0:
            i += 1
        if creditors[j][1] == 0:
            j += 1
    return transfers
