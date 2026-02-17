from subscriptions.models import UserSubscription


def chatbot_quota(user):
    """
    Returns:
      limit: None => not included
             0 => unlimited
             >0 => limited
      used: int
      remaining: 0 / number / "Unlimited"
      no_access: bool
    """

    sub = (
        UserSubscription.objects
        .filter(user=user)
        .select_related("plan")
        .first()
    )

    if not sub or not sub.plan:
        return {"limit": None, "used": 0, "remaining": 0, "no_access": True}

    # reset month usage using your existing function
    sub.reset_monthly_usage()

    limit = sub.plan.max_chatbot_queries  # None = not included, 0 = unlimited
    used = sub.chatbot_queries_used or 0

    # Not included
    if limit is None:
        return {"limit": None, "used": used, "remaining": 0, "no_access": True}

    # Unlimited
    if limit == 0:
        return {"limit": 0, "used": used, "remaining": "Unlimited", "no_access": False}

    # Limited
    remaining = max(limit - used, 0)
    return {"limit": limit, "used": used, "remaining": remaining, "no_access": False}
