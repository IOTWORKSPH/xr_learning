"""Built-in practice lessons, kept separate from educators' private drafts."""
LESSONS = {
    "electric-motor": {
        "slug": "electric-motor", "title": "Inside an electric motor", "subject": "Engineering",
        "duration": "4 min", "art": "motor", "label": "A concept illustration of a motor rotor and stator",
        "description": "Meet the moving parts behind an everyday machine.",
        "intro": "A motor turns electrical energy into movement. Start by identifying two of its main parts: the stator and the rotor.",
        "concepts": [("The stator", "The stator is the stationary part of a motor. Its magnetic field interacts with the rotor."), ("The rotor", "The rotor is the rotating part. It turns inside the stator and transfers motion through the shaft."), ("The big picture", "Different motor designs create magnetic fields in different ways. The shared idea is an interaction that produces rotation.")],
        "question": "Which part of a motor rotates?", "options": [("stator", "The stator"), ("rotor", "The rotor"), ("housing", "The outer housing")],
        "answer": "rotor", "hint": "Think about the part connected to the turning shaft.",
    },
    "inside-a-leaf": {
        "slug": "inside-a-leaf", "title": "A closer look at a leaf", "subject": "Natural science",
        "duration": "3 min", "art": "leaf", "label": "A concept illustration of a leaf with branching veins",
        "description": "Discover a tiny network hiding in plain sight.",
        "intro": "A leaf is more than a green surface. Its shape, veins, and cells help a plant capture light and exchange materials with its surroundings.",
        "concepts": [("The leaf blade", "The broad surface of a leaf helps capture light. In photosynthesis, plants use light energy to make sugars."), ("A branching network", "Veins transport water and other materials through the leaf. They also help support its structure."), ("Look for a pattern", "Notice the central vein and the smaller veins branching from it. Leaves vary in shape and vein patterns across plants.")],
        "question": "Which structures transport water through a leaf?", "options": [("veins", "The veins"), ("outline", "The outer outline"), ("shadow", "The leaf’s shadow")],
        "answer": "veins", "hint": "Look for the branching network inside the leaf.",
    },
    "meet-the-microscope": {
        "slug": "meet-the-microscope", "title": "Meet the microscope", "subject": "Lab essentials",
        "duration": "4 min", "art": "microscope", "label": "A concept illustration of a microscope eyepiece, stage and base",
        "description": "Get familiar with a tool for seeing a smaller world.",
        "intro": "A light microscope uses lenses to magnify a specimen. Knowing the main parts helps you understand what each one contributes to the view.",
        "concepts": [("The lenses", "The eyepiece is the lens you look through. Objective lenses near the specimen provide different levels of magnification."), ("The stage", "The stage is the platform that supports the specimen slide beneath the objective lens."), ("A clear view", "Light passes through or reflects from a specimen, depending on the microscope. Focus controls adjust the view so details can be seen clearly.")],
        "question": "Which part supports the specimen slide?", "options": [("eyepiece", "The eyepiece"), ("stage", "The stage"), ("base", "The base")],
        "answer": "stage", "hint": "It is the platform just below the objective lens.",
    },
}
