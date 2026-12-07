"""Reviewable lesson starters; these never create or publish records on GET.

Circuit-breaker references:
https://www.se.com/us/en/faqs/FAQ000282565/
https://www.se.com/au/en/faqs/FA232232/
Schneider Electric GDE27607, Safety Precautions (QO/QOB instruction bulletin).
This is generic identification content, not a model-specific installation guide.
"""

CIRCUIT_BREAKER = {
    "title": "Electrical Safety Devices: Plug-In Circuit Breaker",
    "learning_goal": "Identify the visible parts and label ratings of a plug-in circuit breaker, explain overload and short-circuit protection, and distinguish overcurrent protection from personal shock protection.",
    "trigger_type": "both",
    "reflection_question": "Why must a plug-in breaker match its approved panel, and why does an OFF handle alone not prove that equipment is safe to touch?",
    "explanation": (
        "MEET THE DEVICE\n"
        "A plug-in (plug-on) circuit breaker is an overcurrent protective device used in a compatible distribution panel. It interrupts a circuit under specified overload or short-circuit conditions, helping protect circuit wiring. It is not a plug for a wall socket.\n\n"
        "LOOK CLOSELY\n"
        "Using a photograph or an isolated training specimen, identify the operating handle, insulating case, rating label, load terminal, and plug-on contact where visible. The arrangement varies by manufacturer and model. Read the current rating (A), voltage rating (V), and model or series from the actual label; do not assume a sample rating applies to every breaker.\n\n"
        "UNDERSTAND THE PROTECTION\n"
        "In a common thermal-magnetic breaker, the thermal mechanism responds to sustained overcurrent, while the magnetic mechanism responds rapidly to sufficiently high fault current. Exact trip behavior depends on the device and its manufacturer documentation. A standard overcurrent breaker does not replace an RCD or GFCI intended for additional shock protection; check which protective functions the actual device provides.\n\n"
        "WHAT PLUG-IN MEANS\n"
        "Plug-in describes the connection to the panel bus. Only manufacturer-approved or otherwise specifically listed compatible breakers may be used. Similar appearance does not establish compatibility.\n\n"
        "EXPLORE SAFELY\n"
        "This is a visual-identification lesson, not an installation exercise. Learners must not remove panel covers, install or remove breakers, touch conductors, or create overloads or short circuits. An OFF handle alone does not establish that equipment is de-energized. Work on electrical equipment belongs to qualified personnel following isolation, verification of absence of voltage, and applicable safe-work procedures.\n\n"
        "PLANNED AR EXPLORATION\n"
        "Use a QR code on the lesson card or a clear printed image of the breaker to reach the same planned experience. Future model annotations can point out the handle, label, case, terminal, and connection contact. Confirm the exact breaker model before choosing the image and 3D asset."
    ),
}
