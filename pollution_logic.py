"""
Pollution Detection Logic – Rule-Based Classification System

Classifies water quality as Safe / Moderate / Unsafe based on:
- pH level (ideal: 6.5 – 8.5)
- Turbidity in NTU (ideal: < 10)
- Dissolved Oxygen in mg/L (ideal: > 6)

Also generates severity, possible causes, and recommended actions.
"""


def classify_water(pH: float, turbidity: float, dissolved_oxygen: float) -> dict:
    """
    Classify a single water reading and return status + insights.
    """
    issues = []

    # --- pH Analysis ---
    if pH < 5.0 or pH > 9.5:
        issues.append(("pH", "critical", pH))
    elif pH < 6.0 or pH > 9.0:
        issues.append(("pH", "warning", pH))
    elif pH < 6.5 or pH > 8.5:
        issues.append(("pH", "mild", pH))

    # --- Turbidity Analysis ---
    if turbidity > 50:
        issues.append(("turbidity", "critical", turbidity))
    elif turbidity > 25:
        issues.append(("turbidity", "warning", turbidity))
    elif turbidity > 10:
        issues.append(("turbidity", "mild", turbidity))

    # --- Dissolved Oxygen Analysis ---
    if dissolved_oxygen < 2.0:
        issues.append(("dissolved_oxygen", "critical", dissolved_oxygen))
    elif dissolved_oxygen < 4.0:
        issues.append(("dissolved_oxygen", "warning", dissolved_oxygen))
    elif dissolved_oxygen < 6.0:
        issues.append(("dissolved_oxygen", "mild", dissolved_oxygen))

    # --- Overall Classification ---
    critical_count = sum(1 for _, severity, _ in issues if severity == "critical")
    warning_count = sum(1 for _, severity, _ in issues if severity == "warning")
    mild_count = sum(1 for _, severity, _ in issues if severity == "mild")

    if critical_count >= 1:
        status = "unsafe"
        severity = "High"
        color = "red"
    elif warning_count >= 2 or (warning_count >= 1 and mild_count >= 1):
        status = "unsafe"
        severity = "High"
        color = "red"
    elif warning_count >= 1:
        status = "moderate"
        severity = "Medium"
        color = "yellow"
    elif mild_count >= 2:
        status = "moderate"
        severity = "Medium"
        color = "yellow"
    elif mild_count >= 1:
        status = "moderate"
        severity = "Low"
        color = "yellow"
    else:
        status = "safe"
        severity = "None"
        color = "green"

    # --- Generate Insights ---
    causes = _get_possible_causes(issues, pH, turbidity, dissolved_oxygen)
    actions = _get_suggested_actions(status, issues)
    alert = status == "unsafe"

    return {
        "status": status,
        "severity": severity,
        "color": color,
        "alert": alert,
        "causes": causes,
        "actions": actions,
        "parameter_status": {
            "pH": _param_status(pH, 6.5, 8.5, 5.0, 9.5),
            "turbidity": _param_status_inverse(turbidity, 10, 25, 50),
            "dissolved_oxygen": _param_status_do(dissolved_oxygen, 6.0, 4.0, 2.0),
        }
    }


def _param_status(value, safe_low, safe_high, critical_low, critical_high):
    if safe_low <= value <= safe_high:
        return "safe"
    elif critical_low <= value <= critical_high:
        return "warning"
    else:
        return "critical"


def _param_status_inverse(value, safe_max, warning_max, critical_max):
    if value <= safe_max:
        return "safe"
    elif value <= warning_max:
        return "warning"
    elif value <= critical_max:
        return "warning"
    else:
        return "critical"


def _param_status_do(value, safe_min, warning_min, critical_min):
    if value >= safe_min:
        return "safe"
    elif value >= warning_min:
        return "warning"
    else:
        return "critical"


def _get_possible_causes(issues, pH, turbidity, dissolved_oxygen):
    causes = []

    for param, severity, value in issues:
        if param == "pH":
            if value < 6.0:
                causes.append("Acidic contamination — possible industrial discharge or acid rain")
            elif value > 8.5:
                causes.append("Alkaline contamination — possible detergent or chemical waste runoff")
            else:
                causes.append("Slight pH imbalance — possible agricultural runoff")

        elif param == "turbidity":
            if severity == "critical":
                causes.append("Very high sediment load — likely sewage discharge or construction runoff")
            elif severity == "warning":
                causes.append("Elevated turbidity — possible soil erosion or stormwater runoff")
            else:
                causes.append("Mild turbidity increase — possible algae bloom or organic matter")

        elif param == "dissolved_oxygen":
            if severity == "critical":
                causes.append("Severely low oxygen — possible eutrophication or heavy organic waste")
            elif severity == "warning":
                causes.append("Low dissolved oxygen — possible nutrient pollution or thermal discharge")
            else:
                causes.append("Slightly reduced oxygen — possible urbanization impact")

    if not causes:
        causes.append("No significant pollution indicators detected")

    return causes


def _get_suggested_actions(status, issues):
    actions = []

    if status == "unsafe":
        actions.append("⚠️ Avoid direct contact with and consumption of this water")
        actions.append("🔬 Immediate laboratory testing recommended")
        actions.append("📢 Notify local water authority for urgent investigation")

        for param, severity, _ in issues:
            if param == "pH" and severity == "critical":
                actions.append("🧪 pH neutralization treatment required")
            if param == "turbidity" and severity == "critical":
                actions.append("🏗️ Identify and stop source of sediment/sewage discharge")
            if param == "dissolved_oxygen" and severity == "critical":
                actions.append("💨 Emergency aeration of the water body needed")

    elif status == "moderate":
        actions.append("⚡ Water may require filtration before use")
        actions.append("📊 Increase monitoring frequency for this location")
        actions.append("🔍 Investigate nearby land-use changes or discharge sources")

    else:
        actions.append("✅ Water quality is within safe limits")
        actions.append("📋 Continue routine monitoring")

    return actions
