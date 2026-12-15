"""Write data/source_register.csv and data/study24/MANIFEST.csv from the files on disk.

Run: python src/01_register_sources.py. Raw documents stay in data_raw/ (git-ignored). Study 24 inputs were copied from
the study 24 repository at tag v1.0.2 (git show v1.0.2:<path>).
"""
import csv
from pathlib import Path

from vio.sources import sha256_file

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ["source_id", "title", "url", "file", "sha256", "accessed", "note"]
TODAY = "2026-12-15"
PPQS = "https://ppqs.gov.in/sites/default/files/"
NCVBDC = "https://ncvbdc.mohfw.gov.in/"
IRIS = "https://iris.who.int/server/api/core/bitstreams/"
DOCUMENTS = [
    ("cib_public_health_list", "CIB&RC: formulations approved for public health, household and rodenticide use "
     "(updated 31.07.2026)", PPQS + "7._formulation_approved_for_public_health_household_and_rodenticideUpdated_"
     "31.07.2026.pdf", "data_raw/cib_public_health_list.pdf", "copy of the study 24 archive; hash as there"),
    ("dppqs_table10", "DPPQS pesticide-wise consumption of indigenous pesticides, 2021-22 to 2025-26",
     PPQS + "10_pesticide-wise_consumption_of_indigenuous_pesticides_0.xlsx",
     "data_raw/dppqs_pesticidewise_consumption_2021-26.xlsx", "all uses together; 2025-26 provisional"),
    ("dppqs_table7", "DPPQS pesticide-wise import of pesticides, 2021-22 to 2025-26",
     PPQS + "7_Pesticidewise%20_Import_%20of_%20Pesticides%20_7.xlsx", "data_raw/dppqs_import_2021-26.xlsx", ""),
    ("irac_moa", "IRAC Mode of Action Classification Scheme, version 11.5 (February 2026)",
     "https://irac-online.org/documents/moa-classification/", "data_raw/irac_moa.pdf",
     "copyright IRAC; not redistributed"),
    ("who_test_procedures", "WHO. Manual for monitoring insecticide resistance in mosquito vectors and selecting "
     "appropriate interventions (2022)", IRIS + "c1272c09-2fd3-4eed-a262-887b4ed3968c/content",
     "data_raw/who_ir_manual_2022.pdf", "status bands 98% / 90%"),
    ("who_dc_mosquito_2022", "WHO. Determining discriminating concentrations of insecticides for monitoring "
     "resistance in mosquitoes (2022)", IRIS + "8b54ae83-3ad1-4038-adc6-0f0ef5eb42e2/content",
     "data_raw/who_dc_mosquito_2022.pdf", ""),
    ("who_dc_sandfly_2023", "WHO. Determining discriminating concentrations of insecticides for monitoring "
     "resistance in sand flies (2023)", IRIS + "21ca9228-53d5-4e10-918a-33c5cb9ca49b/content",
     "data_raw/who_dc_sandfly_2023.pdf", ""),
    ("who_larvicide_testing_2005", "WHO. Guidelines for laboratory and field testing of mosquito larvicides "
     "(WHO/CDS/WHOPES/GCDPP/2005.13)", IRIS + "1cab30dc-a9bd-4df3-9cce-281fd35e316d/content",
     "data_raw/who_larvicide_testing_2005.pdf", "larval bioassays"),
    ("who_gpirm_2012", "WHO. Global plan for insecticide resistance management in malaria vectors (2012)",
     IRIS + "20a87710-78b9-4a92-879b-a135434e35e3/content", "data_raw/who_gpirm_2012.pdf", ""),
    ("who_gvcr_2017", "WHO. Global vector control response 2017-2030 (2017)",
     IRIS + "68d92417-dd44-437d-bb8b-2befb7bdc732/content", "data_raw/who_gvcr_2017.pdf", ""),
    ("ncvbdc_dosage_irs_larvicide", "NCVBDC technical specification: insecticide formulations and dosage (IRS and "
     "larvicide)", NCVBDC + "Doc/tech-specification/Insecticides-Formulations_Dosage(IRS%20and%20Larvicide).pdf",
     "data_raw/ncvbdc_dosage_irs_larvicide.pdf", "current programme list"),
    ("ncvbdc_malaria_opmanual_2009", "NVBDCP. Operational manual for malaria (2009), Annexure B insecticide policy",
     NCVBDC + "Doc/Malaria-Operational-Manual-2009.pdf", "data_raw/ncvbdc_malaria_opmanual_2009.pdf", ""),
    ("ncvbdc_ka_opguideline_2015", "NVBDCP. Operational guidelines on kala-azar elimination in India (2015)",
     NCVBDC + "Doc/opertional-guideline-KA-2015.pdf", "data_raw/ncvbdc_ka_opguideline_2015.pdf", ""),
    ("ncvbdc_ka_vector_control", "NVBDCP. Guidelines on vector control in kala-azar elimination",
     NCVBDC + "Doc/Guidelines-Vector-Control-KA-Elimination-FINAL.pdf", "data_raw/ncvbdc_ka_vector_control.pdf",
     ""),
    ("ncvbdc_ka_sp_2026", "NCVBDC letter: decentralisation of synthetic pyrethroid (WDP) procurement under kala-azar "
     "(27 March 2026)", NCVBDC + "Doc/Decentralization_of_SP(wdp)_under_Kala-azar_27-March-2026.pdf",
     "data_raw/ncvbdc_ka_sp_2026.pdf", ""),
    ("ncvbdc_entomology_compendium", "NCVBDC. Compendium on entomological surveillance and vector control in India",
     NCVBDC + "WriteReadData/l892s/Compendium-Entomological-Surveillance&Vector-Control-India.pdf",
     "data_raw/ncvbdc_entomology_compendium.pdf", "resistance monitoring"),
    ("ncvbdc_phi_sop_2020", "NCVBDC. SOP for introduction of public health insecticides including biolarvicides "
     "(2020)", NCVBDC + "Doc/Standard-Operating-Procedure-SOP-for-introduction-of-Public-Health-Insecticides-"
     "including-Biolarvicides-in-NCVBDC-2020.pdf", "data_raw/ncvbdc_phi_sop_2020.pdf", ""),
    ("ncvbdc_dengue_ecp", "NCVBDC. Strategy plan of actions, Emergency Contingency Plan for dengue",
     NCVBDC + "Doc/Strategy-plan-actions-ECP-Dengue.pdf", "data_raw/ncvbdc_dengue_ecp.pdf", ""),
    ("ncvbdc_emp", "NVBDCP. Environmental management plan", NCVBDC + "Doc/EMP_final.pdf", "data_raw/ncvbdc_emp.pdf",
     ""),
]
NOTES = [
    ("who_mtm_access", "WHO Malaria Threats Map, insecticide-resistance layer (India)",
     "https://apps.who.int/malaria/maps/threats/",
     "access check: the page loads (HTTP 200, 15 Dec 2026) as an interactive application; no script download was "
     "attempted; India records are read in Phase 2 for cross-checking only"),
]
STUDY24 = ("label_claims_raw.csv", "pesticide_synonyms.csv", "crop_map.csv")


def main():
    rows = [dict(zip(FIELDS, [i, t, u, f, sha256_file(ROOT / f), TODAY, n])) for i, t, u, f, n in DOCUMENTS]
    rows += [dict(zip(FIELDS, [i, t, u, "", "", TODAY, n])) for i, t, u, n in NOTES]
    with open(ROOT / "data" / "source_register.csv", "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    with open(ROOT / "data" / "study24" / "MANIFEST.csv", "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["file", "sha256"])
        for name in STUDY24:
            writer.writerow([name, sha256_file(ROOT / "data" / "study24" / name)])
    print(len(rows), "sources")


if __name__ == "__main__":
    main()
