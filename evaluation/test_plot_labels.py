"""Check plot display data with a synthetic explanation; no model retraining or API calls."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import shap
from prediction.explainer import create_shap_plot


def main():
    features = ['grid','constructorId_category']
    exp = shap.Explanation(values=np.array([[0.08,-0.01]]), base_values=np.array([0.24]),
                           data=np.array([[5.,0.]]), feature_names=features)
    result = {'explanation': exp, 'all_contributions': [
        {'feature':'grid','value':5}, {'feature':'constructorId_category','value':131}]}
    fig = create_shap_plot(result)
    labels = [t.get_text() for a in fig.axes for t in a.get_yticklabels()]
    assert any('131' in t and 'constructorId_category' in t for t in labels), labels
    plt.close(fig)
    print('SHAP display labels: passed')

if __name__ == '__main__':
    main()
