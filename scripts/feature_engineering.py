{
 "cells": [
  {
   "cell_type": "code",
   "execution_count": None,
   "id": "0fe03a14-9a71-497b-8ad1-c405af0e5a06",
   "metadata": {},
   "outputs": [],
   "source": [
    "#!/usr/bin/env python3\n",
    "\"\"\"\n",
    "feature_engineering.py\n",
    "Compute Adstock and Saturation features for Marketing Mix Modelling.\n",
    "\"\"\"\n",
    "\n",
    "import pandas as pd\n",
    "import sys\n",
    "from pathlib import Path\n",
    "\n",
    "def adstock(series, decay):\n",
    "    result = [series.iloc[0]]\n",
    "    for i in range(1, len(series)):\n",
    "        result.append(series.iloc[i] + decay * result[-1])\n",
    "    return pd.Series(result, index=series.index)\n",
    "\n",
    "def hill_saturation(series, alpha, gamma):\n",
    "    return (series**alpha) / (series**alpha + gamma**alpha)\n",
    "\n",
    "def feature_engineering(input_file, output_file, channels, decay=0.5, alpha=1.2, gamma=0.5):\n",
    "    df = pd.read_csv(input_file) if input_file.endswith('.csv') else pd.read_excel(input_file)\n",
    "    \n",
    "    for c in channels:\n",
    "        df[f\"{c}_adstock\"] = adstock(df[c], decay)\n",
    "        df[f\"{c}_saturation\"] = hill_saturation(df[f\"{c}_adstock\"], alpha, gamma)\n",
    "\n",
    "    Path(output_file).parent.mkdir(parents=True, exist_ok=True)\n",
    "    df.to_csv(output_file, index=False)\n",
    "    print(f\"Transformed features saved to {output_file}\")\n",
    "\n",
    "if __name__ == \"__main__\":\n",
    "    input_file = sys.argv[1]\n",
    "    output_file = sys.argv[2]\n",
    "    channels = sys.argv[3].split(\",\")\n",
    "    decay = float(sys.argv[4])\n",
    "    alpha = float(sys.argv[5])\n",
    "    gamma = float(sys.argv[6])\n",
    "    feature_engineering(input_file, output_file, channels, decay, alpha, gamma)"
   ]
  }
 ],
 "metadata": {
  "kernelspec": {
   "display_name": "Python [conda env:base] *",
   "language": "python",
   "name": "conda-base-py"
  },
  "language_info": {
   "codemirror_mode": {
    "name": "ipython",
    "version": 3
   },
   "file_extension": ".py",
   "mimetype": "text/x-python",
   "name": "python",
   "nbconvert_exporter": "python",
   "pygments_lexer": "ipython3",
   "version": "3.13.5"
  }
 },
 "nbformat": 4,
 "nbformat_minor": 5
}
