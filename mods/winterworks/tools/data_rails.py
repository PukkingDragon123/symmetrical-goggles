"""Rails and trains, round 2 (docs/ROUND_2.md section 4): the Locomotive Engineer villager profession and the new
minecart models. Called by tools/gen_data.py.

The engineer's clothes are drawn by examples/src/winterworks_engineer_art.py, his work sound is made by
tools/sounds/build_sounds.py (recipe "entity.villager.work_locomotive_engineer"), and the minecart models come from
examples/src/winterworks_minecarts.py (python -m lowpix mc export).
"""


def run(ctx):
    import os
    # the brake spark (textures: examples/src/winterworks_minecarts.py)
    ctx.write(os.path.join(ctx.A, "particles", "rail_spark.json"),
              {"textures": [f"{ctx.M}:rail_spark_{i}" for i in range(4)]})
    # a plain rail is a job site any unemployed villager may claim
    ctx.write(os.path.join(ctx.D, "minecraft", "tags", "point_of_interest_type", "acquirable_job_site.json"),
              {"replace": False, "values": [f"{ctx.M}:locomotive_engineer"]})
    ctx.write(os.path.join(ctx.L, "rails.json"), {
        "entity.minecraft.villager.locomotive_engineer": "Locomotive Engineer",
        "message.winterworks.couple.spare": "Coupled! Train length: %s (that chain is good for one more)",
    })
