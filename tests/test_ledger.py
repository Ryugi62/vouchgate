from domain.ledger import replay

def ev(i, agent, verifier, claimed, truth, audited):
    return dict(i=i, agent=agent, verifier=verifier, verdict_pass=claimed, truth_pass=truth, audited=audited)

def test_promotion_after_verified_successes():
    evs=[ev(k,"w1","v1",True,True,False) for k in range(5)]
    r=replay(evs, promote_after=5, verifier_budget=0.2, min_audits=3)
    assert r["levels"]["w1"]==1 and r["rollbacks"]==0

def test_verifier_over_budget_loses_right_and_rolls_back_its_promotions():
    # v1 passes 5 tasks -> w1 promoted; then audits find v1 false-accepted 2 of 3 audited
    evs=[ev(k,"w1","v1",True,True,False) for k in range(5)]
    evs+= [ev(5,"w2","v1",True,False,True), ev(6,"w2","v1",True,False,True), ev(7,"w2","v1",True,True,True)]
    r=replay(evs, promote_after=5, verifier_budget=0.2, min_audits=3)
    assert r["verifier_revoked"]=={"v1"}
    assert r["levels"]["w1"]==0          # promotion approved by v1 rolled back
    assert r["rollbacks"]==1

def test_failures_demote():
    evs=[ev(k,"w1","v1",True,True,False) for k in range(5)]+[ev(5,"w1","v1",False,False,False)]*3
    r=replay(evs, promote_after=5, verifier_budget=0.5, min_audits=3, demote_after=3)
    assert r["levels"]["w1"]==0
