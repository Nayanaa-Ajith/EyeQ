import matplotlib.pyplot as plt
import os
import datetime

def generate_confidence_chart(gradcams):
    # Extract disease names and confidence values
    labels = list(gradcams.keys())
    confidences = [gradcams[d]['confidence'] for d in labels]

    # Plot chart
    plt.figure(figsize=(6, 4))
    bars = plt.bar(labels, confidences)

    # Highlight top prediction
    top_idx = confidences.index(max(confidences))
    bars[top_idx].set_color('orange')

    plt.xlabel("Diseases")
    plt.ylabel("Confidence (%)")
    plt.title("Top 4 Predictions")

    # Save chart
    os.makedirs("app/static/charts", exist_ok=True)
    filename = f"confidence_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    filepath = os.path.join("app/static/charts", filename)
    plt.savefig(filepath, bbox_inches="tight")
    plt.close()

    return f"static/charts/{filename}"
