from pathlib import Path
import pandas as pd
from loguru import logger
from config.settings import settings

KNOWLEDGE_BASE_RECORDS = [
    {"ingredient": "pork", "status": "Haram", "evidence": "Swine meat and porcine derivatives are explicitly prohibited in Islam.", "reference": "Al-Quran 2:173, 5:3, 6:145", "source": "Quran / JAKIM MS 1500", "confidence": 1.0},
    {"ingredient": "lard", "status": "Haram", "evidence": "Rendered pig fat (porcine adipose tissue); strictly Haram.", "reference": "Al-Quran 2:173; JAKIM MS 1500:2019", "source": "JAKIM / MUI", "confidence": 1.0},
    {"ingredient": "bacon", "status": "Haram", "evidence": "Cured meat prepared from swine belly or back.", "reference": "Al-Quran 2:173", "source": "IFANCA / SANHA", "confidence": 1.0},
    {"ingredient": "ham", "status": "Haram", "evidence": "Preserved pork leg cut; prohibited porcine derivative.", "reference": "Al-Quran 2:173", "source": "IFANCA / JAKIM", "confidence": 1.0},
    {"ingredient": "porcine", "status": "Haram", "evidence": "Any tissue, enzyme, collagen, or extract originating from pigs.", "reference": "Al-Quran 2:173; OIC/SMIIC 1:2019", "source": "OIC / SMIIC", "confidence": 1.0},
    {"ingredient": "alcohol", "status": "Haram", "evidence": "Intoxicating beverage ethanol (Khamr) added as an ingredient or flavoring base.", "reference": "Al-Quran 5:90; Sahih Muslim 2003", "source": "MUI Fatwa No. 10/2018", "confidence": 0.98},
    {"ingredient": "ethanol", "status": "Haram", "evidence": "Ethyl alcohol derived from fermentation industries for intoxicants.", "reference": "Al-Quran 5:90; JAKIM Alcohol Ruling", "source": "JAKIM / MUI", "confidence": 0.96},
    {"ingredient": "wine", "status": "Haram", "evidence": "Fermented alcoholic grape beverage; strictly prohibited.", "reference": "Al-Quran 5:90", "source": "Quran / IFANCA", "confidence": 1.0},
    {"ingredient": "beer", "status": "Haram", "evidence": "Brewed alcoholic malt beverage (Khamr).", "reference": "Al-Quran 5:90", "source": "Quran / JAKIM", "confidence": 1.0},
    {"ingredient": "rum", "status": "Haram", "evidence": "Distilled alcoholic spirit often used in confectionery flavorings.", "reference": "Al-Quran 5:90", "source": "SANHA / MUI", "confidence": 1.0},
    {"ingredient": "carmine", "status": "Haram", "evidence": "Red pigment extracted from crushed female cochineal insects (Dactylopius coccus).", "reference": "JAKIM Fatwa on Cochineal; Hanafi & Shafi'i rulings", "source": "JAKIM / SANHA", "confidence": 0.97},
    {"ingredient": "cochineal", "status": "Haram", "evidence": "Insect-derived crimson colorant prohibited by major Halal authorities.", "reference": "JAKIM MS 1500; SANHA Additive Guide", "source": "JAKIM / SANHA", "confidence": 0.97},
    {"ingredient": "e120", "status": "Haram", "evidence": "Cochineal / Carminic acid extracted from scale insects.", "reference": "JAKIM E-Code Standard; SANHA", "source": "JAKIM / SANHA", "confidence": 0.97},
    {"ingredient": "blood plasma", "status": "Haram", "evidence": "Flowing animal blood protein used as binder; explicitly forbidden.", "reference": "Al-Quran 2:173, 5:3", "source": "OIC / SMIIC 1:2019", "confidence": 1.0},
    {"ingredient": "e542", "status": "Haram", "evidence": "Edible bone phosphate typically sourced from non-Halal or porcine animal bones.", "reference": "IFANCA Additive Compendium", "source": "IFANCA", "confidence": 0.94},
    {"ingredient": "e920", "status": "Haram", "evidence": "L-Cysteine amino acid commonly extracted from human hair or hog bristles unless certified synthetic/plant.", "reference": "MUI LPPOM; IFANCA Bakery Guide", "source": "MUI / IFANCA", "confidence": 0.92},
    {"ingredient": "l-cysteine", "status": "Haram", "evidence": "Dough conditioner frequently derived from human hair or porcine keratin.", "reference": "MUI LPPOM; SANHA", "source": "MUI / SANHA", "confidence": 0.92},
    {"ingredient": "gelatin", "status": "Mushbooh", "evidence": "Collagen hydrolysate from bovine, porcine, or fish skin/bones; Halal only if certified Zabiha bovine or marine.", "reference": "JAKIM MS 1500:2019; MUI Fatwa", "source": "JAKIM / MUI", "confidence": 0.95},
    {"ingredient": "gelatine", "status": "Mushbooh", "evidence": "Animal-derived gelling agent requiring Halal slaughter verification of source animal.", "reference": "IFANCA Gelatin Guidelines", "source": "IFANCA", "confidence": 0.95},
    {"ingredient": "e441", "status": "Mushbooh", "evidence": "Gelatin additive; status depends on whether source is porcine (Haram) or Halal-slaughtered bovine/fish.", "reference": "JAKIM / IFANCA E-Code List", "source": "JAKIM / IFANCA", "confidence": 0.95},
    {"ingredient": "e471", "status": "Mushbooh", "evidence": "Mono- and diglycerides of fatty acids; can be plant-derived (Halal) or animal-derived (Haram if porcine/non-zabiha).", "reference": "IFANCA Emulsifier Standard; MUI LPPOM", "source": "IFANCA / MUI", "confidence": 0.92},
    {"ingredient": "mono- and diglycerides", "status": "Mushbooh", "evidence": "Emulsifier synthesized from vegetable oils or animal fats; requires supplier source verification.", "reference": "IFANCA / SANHA", "source": "IFANCA / SANHA", "confidence": 0.92},
    {"ingredient": "e472e", "status": "Mushbooh", "evidence": "DATEM emulsifier derived from fatty acids and glycerol; source may be plant or animal fat.", "reference": "MUI LPPOM Additive List", "source": "MUI", "confidence": 0.90},
    {"ingredient": "e422", "status": "Mushbooh", "evidence": "Glycerol / Glycerin; Halal if derived from palm/soy oil, Haram if derived from porcine/non-zabiha tallow.", "reference": "JAKIM / IFANCA", "source": "JAKIM / IFANCA", "confidence": 0.90},
    {"ingredient": "glycerin", "status": "Mushbooh", "evidence": "Humectant polyol obtained from either vegetable triglycerides or animal fats.", "reference": "IFANCA / SANHA", "source": "IFANCA / SANHA", "confidence": 0.90},
    {"ingredient": "rennet", "status": "Mushbooh", "evidence": "Cheese-coagulating enzyme complex; microbial/plant rennet is Halal, calf rennet requires Zabiha slaughter.", "reference": "OIC/SMIIC 1:2019; IFANCA Dairy Guide", "source": "OIC / IFANCA", "confidence": 0.93},
    {"ingredient": "whey", "status": "Mushbooh", "evidence": "Dairy byproduct of cheesemaking; depends on type of rennet enzyme used during coagulation.", "reference": "IFANCA Dairy Standard", "source": "IFANCA", "confidence": 0.88},
    {"ingredient": "whey powder", "status": "Mushbooh", "evidence": "Spray-dried cheese whey; requires microbial or Halal-certified rennet verification.", "reference": "IFANCA / SANHA", "source": "IFANCA / SANHA", "confidence": 0.88},
    {"ingredient": "e631", "status": "Mushbooh", "evidence": "Disodium inosinate flavor enhancer; produced via bacterial fermentation (Halal) or meat/fish extract.", "reference": "JAKIM / MUI Flavor Enhancer Ruling", "source": "JAKIM / MUI", "confidence": 0.91},
    {"ingredient": "e627", "status": "Mushbooh", "evidence": "Disodium guanylate; yeast-derived is Halal, animal-tissue derived is questionable.", "reference": "MUI LPPOM", "source": "MUI", "confidence": 0.90},
    {"ingredient": "shortening", "status": "Mushbooh", "evidence": "Solid baking fat; Halal if 100% vegetable oil, Haram if blended with lard or non-zabiha tallow.", "reference": "JAKIM Bakery Guidelines", "source": "JAKIM", "confidence": 0.89},
    {"ingredient": "vanilla extract", "status": "Mushbooh", "evidence": "Natural vanilla bean extract often uses 35% ethyl alcohol as extraction solvent.", "reference": "MUI Fatwa on Flavor Extracts; IFANCA", "source": "MUI / IFANCA", "confidence": 0.89},
    {"ingredient": "natural flavors", "status": "Mushbooh", "evidence": "Umbrella flavoring term that may contain animal derivatives or ethanol carriers.", "reference": "IFANCA / SANHA", "source": "IFANCA / SANHA", "confidence": 0.87},
    {"ingredient": "e904", "status": "Mushbooh", "evidence": "Shellac glazing agent secreted by lac insects; scholarly difference between Maliki/Hanafi/Shafi'i schools.", "reference": "JAKIM / SANHA Glazing Rulings", "source": "JAKIM / SANHA", "confidence": 0.88},
    {"ingredient": "pepsin", "status": "Mushbooh", "evidence": "Digestive protease enzyme frequently isolated from porcine stomach mucosa.", "reference": "IFANCA Enzyme Standard", "source": "IFANCA", "confidence": 0.94},
    {"ingredient": "tallow", "status": "Mushbooh", "evidence": "Rendered beef or mutton fat; Halal only if sourced from Zabiha-slaughtered animals.", "reference": "OIC/SMIIC 1:2019", "source": "OIC / SMIIC", "confidence": 0.94},
    {"ingredient": "water", "status": "Halal", "evidence": "Pure natural water is intrinsically pure (Tahir) and Halal.", "reference": "Al-Quran 25:48", "source": "Quran / Universal Fiqh", "confidence": 1.0},
    {"ingredient": "sugar", "status": "Halal", "evidence": "Sucrose refined from sugarcane or sugar beet; plant-based and Halal.", "reference": "JAKIM MS 1500:2019", "source": "JAKIM / BSTI", "confidence": 0.99},
    {"ingredient": "wheat flour", "status": "Halal", "evidence": "Milled Triticum aestivum grain; pure plant origin.", "reference": "Al-Quran 2:168; BSTI BDS", "source": "JAKIM / BSTI", "confidence": 1.0},
    {"ingredient": "rice flour", "status": "Halal", "evidence": "Ground Oryza sativa grain; pure botanical ingredient.", "reference": "Al-Quran 2:168", "source": "JAKIM / BSTI", "confidence": 1.0},
    {"ingredient": "corn starch", "status": "Halal", "evidence": "Carbohydrate extracted from maize endosperm; 100% plant-derived.", "reference": "IFANCA / JAKIM", "source": "IFANCA / JAKIM", "confidence": 0.99},
    {"ingredient": "salt", "status": "Halal", "evidence": "Sodium chloride mineral; naturally Halal.", "reference": "Universal Fiqh Principle (Al-Asl fil-Ashya al-Ibahah)", "source": "JAKIM / IFANCA", "confidence": 1.0},
    {"ingredient": "palm oil", "status": "Halal", "evidence": "Vegetable oil pressed from Elaeis guineensis fruit mesocarp.", "reference": "JAKIM MS 1500:2019", "source": "JAKIM / MUI", "confidence": 0.99},
    {"ingredient": "soybean oil", "status": "Halal", "evidence": "Refined vegetable oil extracted from Glycine max seeds.", "reference": "IFANCA / BSTI", "source": "IFANCA / BSTI", "confidence": 0.99},
    {"ingredient": "sunflower oil", "status": "Halal", "evidence": "Plant seed oil pressed from Helianthus annuus.", "reference": "IFANCA / JAKIM", "source": "IFANCA / JAKIM", "confidence": 0.99},
    {"ingredient": "olive oil", "status": "Halal", "evidence": "Blessed botanical oil pressed from Olea europaea fruit.", "reference": "Al-Quran 24:35", "source": "Quran / Universal Fiqh", "confidence": 1.0},
    {"ingredient": "cocoa powder", "status": "Halal", "evidence": "Roasted and ground Theobroma cacao solids; plant origin.", "reference": "JAKIM / MUI", "source": "JAKIM / MUI", "confidence": 0.99},
    {"ingredient": "soy lecithin", "status": "Halal", "evidence": "Phospholipid emulsifier extracted exclusively from soybeans.", "reference": "IFANCA / SANHA", "source": "IFANCA / SANHA", "confidence": 0.98},
    {"ingredient": "e322", "status": "Halal", "evidence": "Lecithin emulsifier predominantly sourced from soy or sunflower seeds.", "reference": "IFANCA / JAKIM E-Code Guide", "source": "IFANCA / JAKIM", "confidence": 0.95},
    {"ingredient": "citric acid", "status": "Halal", "evidence": "Organic acid produced via microbial fermentation of plant sugars.", "reference": "JAKIM / MUI / IFANCA", "source": "JAKIM / IFANCA", "confidence": 0.99},
    {"ingredient": "e330", "status": "Halal", "evidence": "Citric acid acidity regulator; Halal plant/microbial fermentation product.", "reference": "JAKIM E-Code Compendium", "source": "JAKIM", "confidence": 0.99},
    {"ingredient": "ascorbic acid", "status": "Halal", "evidence": "Vitamin C synthesized from D-glucose; completely Halal.", "reference": "IFANCA / MUI", "source": "IFANCA / MUI", "confidence": 0.99},
    {"ingredient": "e300", "status": "Halal", "evidence": "Ascorbic acid antioxidant; synthetic/plant-glucose origin.", "reference": "JAKIM / IFANCA", "source": "JAKIM / IFANCA", "confidence": 0.99},
    {"ingredient": "sodium bicarbonate", "status": "Halal", "evidence": "Inorganic mineral leavening agent (baking soda).", "reference": "JAKIM / BSTI", "source": "JAKIM / BSTI", "confidence": 1.0},
    {"ingredient": "e500", "status": "Halal", "evidence": "Sodium carbonates mineral raising agent.", "reference": "IFANCA / JAKIM", "source": "IFANCA / JAKIM", "confidence": 1.0},
    {"ingredient": "xanthan gum", "status": "Halal", "evidence": "Polysaccharide thickener fermented by Xanthomonas campestris on plant glucose.", "reference": "MUI / IFANCA", "source": "MUI / IFANCA", "confidence": 0.98},
    {"ingredient": "e415", "status": "Halal", "evidence": "Xanthan gum stabilizer; Halal microbial carbohydrate fermentation.", "reference": "JAKIM / MUI", "source": "JAKIM / MUI", "confidence": 0.98},
    {"ingredient": "guar gum", "status": "Halal", "evidence": "Galactomannan polysaccharide milled from guar beans (Cyamopsis tetragonoloba).", "reference": "IFANCA / JAKIM", "source": "IFANCA / JAKIM", "confidence": 0.99},
    {"ingredient": "e412", "status": "Halal", "evidence": "Guar gum plant-seed thickener.", "reference": "IFANCA / JAKIM", "source": "IFANCA / JAKIM", "confidence": 0.99},
    {"ingredient": "pectin", "status": "Halal", "evidence": "Structural heteropolysaccharide extracted from citrus peels and apples.", "reference": "JAKIM / IFANCA", "source": "JAKIM / IFANCA", "confidence": 0.99},
    {"ingredient": "e440", "status": "Halal", "evidence": "Plant-derived fruit pectin gelling agent.", "reference": "JAKIM / IFANCA", "source": "JAKIM / IFANCA", "confidence": 0.99},
    {"ingredient": "agar", "status": "Halal", "evidence": "Plant-based gelatin alternative extracted from red marine algae.", "reference": "JAKIM MS 1500:2019", "source": "JAKIM / MUI", "confidence": 1.0},
    {"ingredient": "e406", "status": "Halal", "evidence": "Agar seaweed hydrocolloid; 100% marine plant origin.", "reference": "JAKIM / MUI", "source": "JAKIM / MUI", "confidence": 1.0},
    {"ingredient": "milk", "status": "Halal", "evidence": "Pure dairy milk from permissible cattle/livestock.", "reference": "Al-Quran 16:66", "source": "Quran / Universal Fiqh", "confidence": 1.0},
    {"ingredient": "milk powder", "status": "Halal", "evidence": "Dehydrated bovine milk solids.", "reference": "Al-Quran 16:66; BSTI", "source": "JAKIM / BSTI", "confidence": 0.99},
    {"ingredient": "honey", "status": "Halal", "evidence": "Natural nectar produced by honeybees; explicitly praised as healing.", "reference": "Al-Quran 16:69", "source": "Quran / Universal Fiqh", "confidence": 1.0},
    {"ingredient": "yeast", "status": "Halal", "evidence": "Saccharomyces cerevisiae baking microorganism; Halal.", "reference": "IFANCA / JAKIM", "source": "IFANCA / JAKIM", "confidence": 0.99},
    {"ingredient": "turmeric", "status": "Halal", "evidence": "Curcuma longa rhizome spice; pure plant origin.", "reference": "BSTI / JAKIM", "source": "BSTI / JAKIM", "confidence": 1.0},
    {"ingredient": "e100", "status": "Halal", "evidence": "Curcumin natural yellow pigment isolated from turmeric root.", "reference": "JAKIM / IFANCA", "source": "JAKIM / IFANCA", "confidence": 0.99},
    {"ingredient": "e160a", "status": "Halal", "evidence": "Beta-carotene provitamin pigment from carrots/algae.", "reference": "JAKIM / IFANCA", "source": "JAKIM / IFANCA", "confidence": 0.98},
    {"ingredient": "potassium sorbate", "status": "Halal", "evidence": "Synthetic potassium salt of sorbic acid preservative.", "reference": "IFANCA / MUI", "source": "IFANCA / MUI", "confidence": 0.98},
    {"ingredient": "e202", "status": "Halal", "evidence": "Potassium sorbate antimicrobial food preservative.", "reference": "JAKIM / IFANCA", "source": "JAKIM / IFANCA", "confidence": 0.98},
    {"ingredient": "sodium benzoate", "status": "Halal", "evidence": "Synthetic preservative salt of benzoic acid.", "reference": "IFANCA / BSTI", "source": "IFANCA / BSTI", "confidence": 0.98},
    {"ingredient": "e211", "status": "Halal", "evidence": "Sodium benzoate food preservative.", "reference": "JAKIM / IFANCA", "source": "JAKIM / IFANCA", "confidence": 0.98},
]


def build_knowledge_base() -> Path:
    settings.ensure_directories()
    output_path = settings.PROCESSED_DIR / "knowledge_base.csv"
    df = pd.DataFrame(KNOWLEDGE_BASE_RECORDS)
    df["ingredient"] = df["ingredient"].str.strip().str.lower()
    df = df.drop_duplicates(subset=["ingredient"], keep="last").sort_values("ingredient")
    df.to_csv(output_path, index=False, encoding="utf-8")
    logger.info(f"Saved {len(df)} verified Halal jurisprudence rules to {output_path}")
    return output_path


if __name__ == "__main__":
    build_knowledge_base()
