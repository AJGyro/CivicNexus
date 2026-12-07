import secrets
from fastapi import HTTPException

from backend.database.db import Base, engine, SessionLocal
from backend.database.migrations import ensure_schema_migrations
from backend.models import orm
from backend.routes import api
from backend.schemas import schemas
from backend.services.seed_service import ensure_governance_extensions
from backend.services.security import get_current_user, require_admin_user


def run_all_tests():
    ensure_schema_migrations(engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        ensure_governance_extensions(db)
        issue_count = db.query(orm.Issue).count()
        assert issue_count >= 380, f"Expected >=380 preserved issues, got {issue_count}"
        print("1. Non-destructive migration preserved issues:", issue_count)

        from backend.services.security import ALL_ROLES
        roles = [r.name for r in db.query(orm.Role).all()]
        assert set(ALL_ROLES).issubset(set(roles)), roles
        print("2. All 9 required roles present (total rows:", len(roles), ")")

        login_res = api.password_login(
            schemas.PasswordLoginRequest(identifier="panchayat_admin_demo", password="CivicDemo@2026"), db
        )
        admin_tok = login_res["access_token"]
        admin_user = get_current_user(authorization=f"Bearer {admin_tok}", db=db)
        assert admin_user.role_name == "Panchayat Admin"
        print("3. PBKDF2 login & Bearer session verified for:", admin_user.display_name)

        sal_issue = db.query(orm.Issue).filter(orm.Issue.panchayat_id == "gp-salamangalam").first()
        try:
            api.approve_resolver(
                schemas.ApprovalRequest(
                    issue_id=sal_issue.issue_id,
                    organisation_id="org-sanitation",
                    decision="Approve",
                ),
                db,
                admin_user,
            )
            assert False, "Should have blocked cross-panchayat approval"
        except HTTPException as ex:
            assert ex.status_code == 403
        print("4. Cross-panchayat isolation enforced (403)")

        mob = f"98{secrets.randbelow(89999999) + 10000000}"
        reg = api.register_user(
            schemas.RegisterRequest(
                display_name="Test Citizen",
                mobile_number=mob,
                password="Password123",
                role_name="Citizen",
                panchayat_id="gp-moulivakkam",
            ),
            db,
        )
        assert reg["user"]["approval_status"] == "Approved"
        otp_req = api.request_otp(schemas.OtpRequest(mobile_number=mob, purpose="login"), db)
        assert otp_req["dev_simulated_otp"] is True
        otp_ver = api.verify_otp_login(
            schemas.OtpVerifyRequest(mobile_number=mob, otp_code=otp_req["dev_otp_code"]), db
        )
        cit_tok = otp_ver["access_token"]
        cit_user = get_current_user(authorization=f"Bearer {cit_tok}", db=db)
        assert cit_user.role_name == "Citizen"
        print("5. Citizen registration + Dev OTP login verified")

        try:
            require_admin_user(cit_user)
            assert False
        except HTTPException as ex:
            assert ex.status_code == 403
        print("6. Citizen RBAC blocked from Admin route (403)")

        mou_issue = db.query(orm.Issue).filter(orm.Issue.panchayat_id == "gp-moulivakkam").first()
        rm = api.run_resolver_match(schemas.ResolverMatchRequest(issue_id=mou_issue.issue_id), db)
        assert "scoring_factors" in rm["best_match"] and "estimated_response_category" in rm["best_match"]
        print("7. Resolver matching scoring_factors & response category:", rm["best_match"]["estimated_response_category"])

        assert len(api.list_gram_sabha("gp-moulivakkam", db)) >= 1
        assert len(api.list_announcements("gp-moulivakkam", db)) >= 1
        assert len(api.list_assets("gp-moulivakkam", db)) >= 1
        sla = api.get_sla_summary("gp-moulivakkam", db)
        dl = api.run_decisionlab_simulation(
            schemas.DecisionLabSimulateRequest(
                panchayat_id="gp-moulivakkam",
                category="Drainage",
                ward_label="Ward 3",
                budget_inr=350000,
                workforce_count=12,
                implementation_days=14,
            ),
            db,
        )
        assert dl["model_label"] == "MODELLED ESTIMATE (CIVICNEXUS DecisionLab)"
        print("8. Governance & DecisionLab verified. SLA overdue:", sla["overdue_sla_count"], "| Risk reduction:", dl["intervention_scenario"]["risk_reduction_pct"])

        api.logout_session(authorization=f"Bearer {admin_tok}", db=db)
        try:
            get_current_user(authorization=f"Bearer {admin_tok}", db=db)
            assert False
        except HTTPException as ex:
            assert ex.status_code == 401
        print("9. Logout token revocation verified (401)")
        print("ALL BACKEND TESTS PASSED")
    finally:
        db.close()


if __name__ == "__main__":
    run_all_tests()
