import os
import json
import google.generativeai as genai


API_KEY = "API_KEY_HERE" #=================API KEY ŠEIT==================
MODEL = "gemini-2.5-flash"
TEMPERATURE = 0.3


INPUT_DIR = "sample_inputs"
OUTPUT_DIR = "outputs"

os.makedirs(OUTPUT_DIR, exist_ok=True)


def load_text(filename):
    with open(filename, "r", encoding="utf-8") as f:
        return f.read()

def create_prompt(jd_text, cv_text):
    return f"""
Tu esi HR analītiķis. Tev ir darba apraksts un kandidāta CV.
Analizē, cik labi CV atbilst darba aprakstam un sagatavo novērtējumu JSON formātā:

JSON struktūra:
{{
  "match_score": 0-100,
  "summary": "Īss apraksts, cik labi CV atbilst JD.",
  "strengths": ["prasmes/pieredze, kas atbilst JD"],
  "missing_requirements": ["prasības, kas CV nav atrodamas"],
  "verdict": "strong match | possible match | not a match"
}}

Darba apraksts:
\"\"\"{jd_text}\"\"\"

Kandidāta CV:
\"\"\"{cv_text}\"\"\"
"""

def analyze_cv(jd_text, cv_path, cv_name):
    cv_text = load_text(cv_path)
    prompt = create_prompt(jd_text, cv_text)

    genai.configure(api_key=API_KEY)
    model = genai.GenerativeModel(MODEL)

    print(f"Analizēju {cv_name}...")

    response = model.generate_content(prompt, generation_config={"temperature": TEMPERATURE})
    result_text = response.text.strip()


    start = result_text.find("{")
    end = result_text.rfind("}") + 1
    json_part = result_text[start:end]

    try:
        data = json.loads(json_part)
    except json.JSONDecodeError:
        print(f"[KĻŪDA] JSON parse kļūda {cv_name}!")
        data = {"match_score": 0, "summary": "Kļūda JSON parsēšanā.", "strengths": [], "missing_requirements": [], "verdict": "error"}


    json_path = os.path.join(OUTPUT_DIR, f"{cv_name}.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


    md_path = os.path.join(OUTPUT_DIR, f"{cv_name}_report.md")
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(f"# 📋 CV vērtējums — {cv_name}\n\n")
        f.write(f"**Atbilstības procents:** {data.get('match_score', 0)}%\n\n")
        f.write(f"**Verdikts:** {data.get('verdict', '').capitalize()}\n\n")
        f.write(f"## Kopsavilkums\n{data.get('summary', '')}\n\n")
        f.write("## Stiprās puses\n")
        for s in data.get("strengths", []):
            f.write(f"- {s}\n")
        f.write("\n## Trūkstošās prasības\n")
        for m in data.get("missing_requirements", []):
            f.write(f"- {m}\n")

    print(f"Gatavs: {cv_name}")


if __name__ == "__main__":
    jd_text = load_text(os.path.join(INPUT_DIR, "jd.txt"))

    for i in range(1, 4):
        cv_name = f"cv{i}"
        cv_path = os.path.join(INPUT_DIR, f"{cv_name}.txt")
        analyze_cv(jd_text, cv_path, cv_name)

    print("\n✅ Visi CV analizēti! Rezultāti ir mapē /outputs/")
