{% extends 'accounts/base.html' %}
{% load static %}

{% block title %}Investment Calculator{% endblock %}

{% block content %}
<div class="calculator-container" style="max-width: 800px; margin: 0 auto; padding: 40px 20px;">
    <div style="text-align: center; margin-bottom: 40px;">
        <h1 style="font-size: 40px; margin-bottom: 8px;">Investment Calculator</h1>
        <p style="color: var(--text-secondary-light);">See how your money can grow</p>
    </div>
    
    <div style="background: var(--bg-card-light); border-radius: 16px; border: 1px solid var(--border-color-light); padding: 32px;">
        <div class="form-group">
            <label>Amount to Invest (USD)</label>
            <input type="range" id="amountSlider" min="50" max="100000" step="50" value="1000" style="width: 100%;">
            <div style="display: flex; justify-content: space-between; font-size: 14px; color: var(--text-secondary-light);">
                <span>$50</span>
                <span>$100,000</span>
            </div>
            <input type="number" id="amountInput" value="1000" min="50" max="100000" style="width: 100%; margin-top: 8px; padding: 12px; background: var(--bg-secondary-light); border: 1px solid var(--border-color-light); border-radius: 8px; color: var(--text-primary-light);">
        </div>
        
        <div class="form-group">
            <label>Investment Plan</label>
            <select id="planSelect" style="width: 100%; padding: 12px; background: var(--bg-secondary-light); border: 1px solid var(--border-color-light); border-radius: 8px; color: var(--text-primary-light);">
                {% for plan in plans %}
                <option value="{{ plan.plan_type }}" {% if forloop.first %}selected{% endif %}>
                    {{ plan.display_name }} - {{ plan.expected_roi_percentage }}% ROI ({{ plan.min_lock_months }} months lock)
                </option>
                {% endfor %}
            </select>
        </div>
        
        <!-- Results -->
        <div id="results" style="margin-top: 32px; padding: 24px; background: var(--bg-secondary-light); border-radius: 12px; display: none;">
            <h3 style="margin-bottom: 16px;">📊 Calculation Results</h3>
            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px;">
                <div>
                    <p style="color: var(--text-secondary-light); font-size: 14px;">Annual ROI</p>
                    <p style="font-size: 24px; font-weight: 700;" id="resultRoi">0%</p>
                </div>
                <div>
                    <p style="color: var(--text-secondary-light); font-size: 14px;">Lock Period</p>
                    <p style="font-size: 24px; font-weight: 700;" id="resultLock">0 months</p>
                </div>
                <div>
                    <p style="color: var(--text-secondary-light); font-size: 14px;">Estimated Return</p>
                    <p style="font-size: 24px; font-weight: 700; color: var(--secondary-color);" id="resultReturn">$0</p>
                </div>
                <div>
                    <p style="color: var(--text-secondary-light); font-size: 14px;">Total Value</p>
                    <p style="font-size: 24px; font-weight: 700; color: var(--primary-color);" id="resultTotal">$0</p>
                </div>
            </div>
            <div style="margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--border-color-light);">
                <p style="color: var(--text-secondary-light); font-size: 14px;">Break-even (early withdrawal fee)</p>
                <p style="font-weight: 600;" id="resultBreakEven">$0</p>
                <p style="color: var(--text-secondary-light); font-size: 13px;">You would need to stay invested for approximately <span id="resultBreakEvenMonths">0</span> months to recover early withdrawal fees.</p>
            </div>
        </div>
        
        <div style="margin-top: 24px; padding-top: 24px; border-top: 1px solid var(--border-color-light); text-align: center;">
            <a href="{% url 'accounts:plans' %}" class="btn-primary" style="padding: 14px 32px;">View All Plans →</a>
        </div>
    </div>
</div>

<script>
    const amountSlider = document.getElementById('amountSlider');
    const amountInput = document.getElementById('amountInput');
    const planSelect = document.getElementById('planSelect');
    const results = document.getElementById('results');
    
    function updateCalculator() {
        const amount = parseFloat(amountInput.value);
        const plan = planSelect.value;
        
        if (amount < 50) {
            results.style.display = 'none';
            return;
        }
        
        fetch(`/api/calculate-roi/?amount=${amount}&plan=${plan}`)
            .then(response => response.json())
            .then(data => {
                if (data.error) {
                    results.style.display = 'none';
                    return;
                }
                results.style.display = 'block';
                document.getElementById('resultRoi').textContent = data.annual_roi + '%';
                document.getElementById('resultLock').textContent = data.lock_months + ' months';
                document.getElementById('resultReturn').textContent = '$' + data.total_return.toFixed(2);
                document.getElementById('resultTotal').textContent = '$' + data.total_value.toFixed(2);
                document.getElementById('resultBreakEven').textContent = '$' + data.break_even_fee.toFixed(2);
                document.getElementById('resultBreakEvenMonths').textContent = data.break_even_months;
            });
    }
    
    amountSlider.addEventListener('input', function() {
        amountInput.value = this.value;
        updateCalculator();
    });
    
    amountInput.addEventListener('input', function() {
        let val = parseFloat(this.value) || 0;
        if (val < 50) val = 50;
        if (val > 100000) val = 100000;
        amountSlider.value = val;
        updateCalculator();
    });
    
    planSelect.addEventListener('change', updateCalculator);
    
    // Initial calculation
    setTimeout(updateCalculator, 300);
</script>
{% endblock %}
