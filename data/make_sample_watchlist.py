"""Create a FICTIONAL watchlist in OpenSanctions 'targets.simple' format, for demos and tests.

Every name here is invented. None refers to a real listed person or company.
"""
import random
from pathlib import Path

from faker import Faker

rng = random.Random(1)
Faker.seed(1)
fakers = [Faker(l) for l in ["en_GB", "de_DE", "es_ES", "pt_BR", "tr_TR", "pl_PL", "it_IT", "fr_FR"]]
EXTRA_FIRST = ["Muhammad", "Ahmed", "Abd al-Rahman", "Yousef", "Alexander", "Sergei", "Yury", "Dmitri", "Olena", "Fatima"]
EXTRA_LAST = ["Al-Hassan", "Karimov", "Petrenko", "Haddad", "Volkov", "Nazarov", "Rahimi", "Saleh", "Orlov", "Bakr"]
COUNTRIES = ["ru", "ir", "kp", "sy", "by", "mm", "ve", "af", "cu", "ye"]
PROGRAMS = ["DEMO-SANCTIONS-A", "DEMO-SANCTIONS-B", "DEMO-ASSET-FREEZE"]

rows = []
for i in range(400):
    f = rng.choice(fakers)
    if rng.random() < 0.3:
        first, last = rng.choice(EXTRA_FIRST), rng.choice(EXTRA_LAST)
    else:
        first, last = f.first_name(), f.last_name()
    middle = f" {f.first_name()}" if rng.random() < 0.35 else ""
    name = f"{first}{middle} {last}"
    alias = f"{last.upper()}, {first}" if rng.random() < 0.5 else ""
    year = rng.randint(1945, 1995)
    rows.append([f"FIC-P{i:04d}", "Person", name, alias, f"{year}-{rng.randint(1,12):02d}-{rng.randint(1,28):02d}",
                 rng.choice(COUNTRIES), rng.choice(PROGRAMS)])
for i in range(150):
    f = rng.choice(fakers)
    name = f"{f.last_name()} {rng.choice(['Trading', 'Shipping', 'Holdings', 'Logistics', 'Industries'])} {rng.choice(['LLC', 'Ltd', 'GmbH', 'JSC', 'S.A.'])}"
    rows.append([f"FIC-E{i:04d}", "Company", name, "", "", rng.choice(COUNTRIES), rng.choice(PROGRAMS)])

out = Path(__file__).with_name("sample_watchlist.csv")
with out.open("w", encoding="utf-8") as fh:
    fh.write("id,schema,name,aliases,birth_date,countries,sanctions,dataset\n")
    for r in rows:
        fh.write(",".join(f'"{x}"' for x in r) + ',"fictional-demo"\n')
print(f"{len(rows)} fictional entries written to {out}")
