from flask import Flask, request, jsonify
from flask_cors import CORS
import google.generativeai as genai
import os, json, re

app = Flask(__name__)
CORS(app)

genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))
model = genai.GenerativeModel("gemini-2.0-flash")

@app.route("/")
def health():
    return jsonify({"status": "ok", "service": "settle-it-api"})

@app.route("/judge", methods=["POST"])
def judge():
    data = request.json
    name_a = data.get("nameA", "Person A")[:30]
    name_b = data.get("nameB", "Person B")[:30]
    arg_a = data.get("argA", "")[:1000]
    arg_b = data.get("argB", "")[:1000]

    if not arg_a or not arg_b:
        return jsonify({"error": "Both arguments required"}), 400

    prompt = f"""You are a witty, fair AI argument judge. Two people are having a disagreement and want you to settle it.

{name_a}'s argument: "{arg_a}"

{name_b}'s argument: "{arg_b}"

Judge this fairly but with personality. Be entertaining. Give a percentage split (must add to 100).

Respond ONLY with valid JSON in this exact format:
{{"winner": "a" or "b", "pctA": number (0-100), "reasoning": "2-4 sentences explaining your ruling. Be specific about WHY the winner wins. Reference their actual points. Be witty."}}

Rules:
- Be fair but decisive. No cop-out 50/50 splits.
- pctA should be between 30 and 85 (no blowouts unless truly deserved)
- Keep reasoning under 200 words
- Be entertaining — this will be shared on social media"""

    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        # Extract JSON from response
        match = re.search(r'\{[^{}]*\}', text, re.DOTALL)
        if match:
            result = json.loads(match.group())
            # Validate
            pct_a = max(15, min(85, int(result.get("pctA", 50))))
            winner = result.get("winner", "a")
            if winner not in ("a", "b"):
                winner = "a" if pct_a > 50 else "b"
            return jsonify({
                "winner": winner,
                "pctA": pct_a,
                "reasoning": result.get("reasoning", "The judge has spoken.")[:500]
            })
        else:
            return jsonify({"error": "AI returned invalid format"}), 500
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
