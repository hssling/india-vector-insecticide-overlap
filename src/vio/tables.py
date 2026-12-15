"""Display tables built from the run outputs (overlap register, evidence map, Table 1)."""


def register_counts(ov):
    """Headline counts of the overlap register: public-health (ph) and household (hh) actives and their overlaps."""
    ph, hh, crop, food = ov["public_health"], ov["household"], ov["crop"], ov["food_crop"]
    return dict(ph=int(ph.sum()), ph_crop=int((ph & crop).sum()), ph_crop_food=int((ph & crop & food).sum()),
                hh=int(hh.sum()), hh_crop=int((hh & crop).sum()), ph_hh=int((ph & hh).sum()),
                all3=int((ph & hh & crop).sum()))
