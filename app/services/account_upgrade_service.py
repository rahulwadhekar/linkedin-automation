from datetime import datetime


def update_account_type(account):

    if not account.created_at:
        return

    days_active = (datetime.utcnow() - account.created_at).days
    connections = account.total_connections or 0

    # Only upgrade forward (never downgrade)
    if account.account_type == "new":
        if days_active >= 21 and connections >= 100:
            account.account_type = "medium"

    elif account.account_type == "medium":
        if days_active >= 48 and connections >= 400:
            account.account_type = "old"