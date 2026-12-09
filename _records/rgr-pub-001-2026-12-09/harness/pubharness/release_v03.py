"""V0.3 checks wrap, rather than replace, the original release safety gates."""
from .checks import evaluate
from .core import Hold, digest
from .drafting import check_store, context_from_inputs
from .release import Release
from .v03_schema import action_window


def email_extra_manifest(manifest):
    extra = manifest["holiday_email_extra"]
    email_id = manifest["variables"]["email_policy"]["email_element_id"]
    email = next(e for e in manifest["variables"]["structured_site_update"]["elements"] if e["element_id"] == email_id)
    return {"kind": manifest["kind"], "standing": {"action_owners": {"email": "harness"}}, "extra_id": extra["extra_id"],
        "core_release_sha256": digest(manifest), "extra": extra, "approved_email_revision": email["approved_revision"],
        "email_policy": manifest["variables"]["email_policy"]}


class ReleaseV03(Release):
    def __init__(self, *args, review_store, input_root, support_loader, extra_approval=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.review_store, self.input_root, self.support_loader = review_store, input_root, support_loader
        self.extra_approval = extra_approval

    def window_for(self, action):
        return action_window(self.manifest, action)

    def approval_for(self, action):
        day = self.manifest["variables"]["schedule"]["release_date"]
        if action == "email" and day == "2026-12-25":
            if not self.extra_approval:
                raise Hold("Holiday email requires its own exact extra approval token")
            return email_extra_manifest(self.manifest), self.extra_approval["token"], self.extra_approval["packet"]
        return super().approval_for(action)

    def gate(self, action):
        if self.manifest["schema_version"] != "0.3.0-dev" or self.manifest["stage"] != "release":
            raise Hold("Only a complete v0.3 release view may reach action gates")
        context = context_from_inputs(self.manifest, self.input_root, self.support_loader())
        receipts = check_store(self.manifest, self.review_store, context, approved=True)
        for r in receipts:
            from .core import append
            append(self.checks, r)
        if any(r["status"] != "pass" for r in receipts):
            raise Hold("C28–C33 hold; regular route has no semantic-review fallback")
        super().gate(action)

    def repair_archive(self):
        self.window = self.window_for("email")
        return super().repair_archive()
