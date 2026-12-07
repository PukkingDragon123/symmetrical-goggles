"""Data for the Fletching Table (Feathers & Flight, docs/feathers/FLETCHING.md): the arrowhead recipes, the vanilla
arrow recipes taken out (arrows are made at the table now), item tags, the layered arrow models and lang.
Called by gen_data.py with ctx = gen_data.Ctx (ctx.write, ctx.A assets dir, ctx.D data dir, ctx.M mod id, ctx.L lang
fragments dir).
"""
import os

HEADS = ["flint", "iron", "gold", "gunpowder"]
HEAD_ITEMS = ["flint_arrowhead", "iron_arrowhead", "golden_arrowhead", "gunpowder_arrowhead"]
FLETCHINGS = ["feather", "parrot", "golden", "eagle"]
NEVER = [{"condition": "fabric:not", "value": {"condition": "fabric:true"}}]


def item_models(ctx):
    models = os.path.join(ctx.A, "models", "item")
    m = ctx.M
    for n in HEAD_ITEMS:
        ctx.write(os.path.join(models, n + ".json"), {"parent": "minecraft:item/generated", "textures": {"layer0": f"{m}:item/{n}"}})

    def layered(head, fl, tipped):
        shaft = "arrow_shaft_gilded" if fl == "golden" else "arrow_shaft"
        tex = {"layer0": f"{m}:item/{shaft}", "layer1": f"{m}:item/arrow_head_{head}", "layer2": f"{m}:item/arrow_fletching_{fl}"}
        if tipped:
            tex["layer3"] = f"{m}:item/arrow_tip"   # tint index 3: the potion's colour
        return {"parent": "minecraft:item/generated", "textures": tex}

    # one model per head x fletching (x tipped); the item properties pick one (the last override that matches wins)
    overrides = []
    for hi, head in enumerate(HEADS):
        for fi, fl in enumerate(FLETCHINGS):
            for tipped in (0, 1):
                name = f"{head}_{fl}" + ("_tipped" if tipped else "")
                ctx.write(os.path.join(models, "fletched_arrow", name + ".json"), layered(head, fl, tipped))
                overrides.append({"predicate": {f"{m}:head": hi / 10, f"{m}:fletching": fi / 10, f"{m}:tipped": tipped},
                                  "model": f"{m}:item/fletched_arrow/{name}"})
    base = layered("iron", "feather", 0)
    base["overrides"] = overrides
    ctx.write(os.path.join(models, "fletched_arrow.json"), base)
    golden = layered("flint", "golden", 0)
    golden["overrides"] = [{"predicate": {f"{m}:head": hi / 10, f"{m}:tipped": tipped},
                            "model": f"{m}:item/fletched_arrow/{head}_golden" + ("_tipped" if tipped else "")}
                           for hi, head in enumerate(HEADS) for tipped in (0, 1)]
    ctx.write(os.path.join(models, "golden_arrow.json"), golden)


def recipes(ctx):
    """Arrowheads at the crafting table (the stick is the shaft they come mounted on); the vanilla arrow, spectral arrow
    and tipped arrow recipes (and their recipe-book advancements) are switched off."""
    m = ctx.M

    def shapeless(name, items, count, unlock):
        ctx.write(os.path.join(ctx.D, m, "recipe", name + ".json"), {
            "type": "minecraft:crafting_shapeless", "category": "equipment",
            "ingredients": [{"item": i} for i in items], "result": {"id": f"{m}:{name}", "count": count}})
        ctx.write(os.path.join(ctx.D, m, "advancement", "recipes", "combat", name + ".json"), {
            "parent": "minecraft:recipes/root",
            "criteria": {
                "has_material": {"trigger": "minecraft:inventory_changed", "conditions": {"items": [{"items": unlock}]}},
                "has_the_recipe": {"trigger": "minecraft:recipe_unlocked", "conditions": {"recipe": f"{m}:{name}"}}},
            "requirements": [["has_material", "has_the_recipe"]],
            "rewards": {"recipes": [f"{m}:{name}"]}})

    shapeless("flint_arrowhead", ["minecraft:flint", "minecraft:stick"], 4, "minecraft:flint")
    shapeless("iron_arrowhead", ["minecraft:iron_nugget"] * 3 + ["minecraft:stick"], 4, "minecraft:iron_nugget")
    shapeless("golden_arrowhead", ["minecraft:gold_nugget"] * 3 + ["minecraft:stick"], 4, "minecraft:gold_nugget")
    shapeless("gunpowder_arrowhead", ["minecraft:gunpowder", "minecraft:flint", "minecraft:stick"], 2, "minecraft:gunpowder")
    for name, kind in (("arrow", "crafting_shaped"), ("spectral_arrow", "crafting_shaped"),
                       ("tipped_arrow", "crafting_special_tippedarrow")):
        ctx.write(os.path.join(ctx.D, "minecraft", "recipe", name + ".json"),
                  {"fabric:load_conditions": NEVER, "type": "minecraft:" + kind, "category": "misc"})
    for name in ("arrow", "spectral_arrow"):
        ctx.write(os.path.join(ctx.D, "minecraft", "advancement", "recipes", "combat", name + ".json"), {
            "fabric:load_conditions": NEVER, "criteria": {"never": {"trigger": "minecraft:impossible"}}})


def tags(ctx):
    m = ctx.M

    def tag(ns, path, values):
        ctx.write(os.path.join(ctx.D, ns, "tags", "item", *path.split("/")) + ".json", {"replace": False, "values": values})

    tag("minecraft", "arrows", [f"{m}:fletched_arrow", f"{m}:golden_arrow"])
    tag(m, "fletching/arrowheads", [f"{m}:{n}" for n in HEAD_ITEMS])
    tag(m, "fletching/feathers", ["minecraft:feather"])
    # the feathers of the other Feathers & Flight areas: optional, so this pack loads without them
    tag(m, "fletching/parrot_feathers", [{"id": f"{m}:parrot_feather", "required": False}])
    tag(m, "fletching/golden_feathers", [{"id": f"{m}:golden_feather", "required": False}])
    tag(m, "fletching/eagle_feathers", [{"id": f"{m}:eagle_feather", "required": False}])


def lang(ctx):
    L = {
        "container.winterworks.fletching_table": "Fletching Table",
        "item.winterworks.flint_arrowhead": "Flint Arrowhead",
        "item.winterworks.iron_arrowhead": "Iron Arrowhead",
        "item.winterworks.golden_arrowhead": "Golden Arrowhead",
        "item.winterworks.gunpowder_arrowhead": "Gunpowder Arrowhead",
        "item.winterworks.fletched_arrow": "Fletched Arrow",
        "item.winterworks.golden_arrow": "Golden Arrow",
        "item.winterworks.fletched_arrow.head.flint": "Flint Arrow",
        "item.winterworks.fletched_arrow.head.iron": "Iron Arrow",
        "item.winterworks.fletched_arrow.head.gold": "Gold-Tipped Arrow",
        "item.winterworks.fletched_arrow.head.gunpowder": "Blast Arrow",
        "item.winterworks.fletched_arrow.fletched.parrot": "Parrot-Fletched %s",
        "item.winterworks.fletched_arrow.fletched.golden": "Golden-Fletched %s",
        "item.winterworks.fletched_arrow.fletched.eagle": "Eagle-Fletched %s",
        "item.winterworks.fletched_arrow.tipped": "%s of %s",
        "item.winterworks.fletched_arrow.spectral": "Glowing %s",
        "entity.winterworks.fletched_arrow": "Arrow",
        "tooltip.winterworks.arrow.parts": "%s, %s",
        "tooltip.winterworks.arrow.head.flint": "Flint head",
        "tooltip.winterworks.arrow.head.iron": "Iron head",
        "tooltip.winterworks.arrow.head.gold": "Gold head",
        "tooltip.winterworks.arrow.head.gunpowder": "Gunpowder head",
        "tooltip.winterworks.arrow.fletching.feather": "feather vanes",
        "tooltip.winterworks.arrow.fletching.parrot": "parrot vanes",
        "tooltip.winterworks.arrow.fletching.golden": "golden vanes",
        "tooltip.winterworks.arrow.fletching.eagle": "eagle vanes",
        "tooltip.winterworks.arrow.stats": "%s damage, %s speed, %ss draw",
        "tooltip.winterworks.arrow.trait.parrot": "Curves in flight, trailing coloured down",
        "tooltip.winterworks.arrow.trait.golden": "Homes in on monsters, trailing gold",
        "tooltip.winterworks.arrow.trait.eagle": "Flies flat and far, like a bullet",
        "tooltip.winterworks.arrow.trait.gunpowder": "Explodes where it hits",
        "gui.winterworks.fletching.start": "Fletch arrows",
        "gui.winterworks.fletching.start.hint": "Makes up to %s, one by one",
        "gui.winterworks.fletching.stop": "Stop",
        "gui.winterworks.fletching.blocked": "Take the arrows out",
        "gui.winterworks.fletching.problem.1": "Feathers and arrowheads make arrows",
        "gui.winterworks.fletching.problem.2": "Add feathers",
        "gui.winterworks.fletching.problem.3": "Add arrowheads",
        "gui.winterworks.fletching.problem.4": "Add a potion or glowstone to tip them",
        "gui.winterworks.fletching.problem.5": "These arrows are already tipped",
        "gui.winterworks.fletching.vial": "%s doses of %s",
        "gui.winterworks.fletching.vial.potion": "potion",
        "gui.winterworks.fletching.vial.empty": "Empty vial",
        "gui.winterworks.fletching.vial.hint": "A potion fills it with %s doses, glowstone with %s",
        "gui.winterworks.fletching.vial.discard": "Shift-click to pour it away",
        "gui.winterworks.fletching.quills": "%s quills of %s",
        "gui.winterworks.fletching.quills.empty": "Quill holder: a feather splits into %s quills",
        "gui.winterworks.fletching.quills.discard": "Shift-click to throw them away",
    }
    ctx.write(os.path.join(ctx.L, "fletching.json"), L)


def run(ctx):
    item_models(ctx)
    recipes(ctx)
    tags(ctx)
    lang(ctx)
