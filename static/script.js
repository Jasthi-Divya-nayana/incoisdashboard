let chart;
let autoUpdate = null;

// -----------------------------
// LOAD DATA (MANUAL + LIVE)
// -----------------------------
async function loadData(isAuto = false) {
    let start = document.getElementById("start").value;
    let end = document.getElementById("end").value;
    let param = document.getElementById("param").value;

    if (!start || !end) {
        if (!isAuto) alert("Select dates");
        return;
    }

    let res = await fetch(`/data?start=${start}&end=${end}`);
    let data = await res.json();

    if (!Array.isArray(data) || data.length === 0) {
        if (!isAuto) alert("No data found");
        return;
    }

    let labels = data.map(d => d.DateTime);
    let values = data.map(d => d[param]);

    // -----------------------------
    // CHART
    // -----------------------------
    if (!chart) {
        const ctx = document.getElementById("chart").getContext("2d");

        chart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: param,
                    data: values,
                    borderWidth: 2,
                    tension: 0.3
                }]
            },
            options: {
                responsive: true,
                animation: false,
                scales: {
                    x: {
                        title: { display: true, text: "Time" }
                    },
                    y: {
                        title: { display: true, text: param }
                    }
                }
            }
        });
    } else {
        chart.data.labels = labels;
        chart.data.datasets[0].data = values;
        chart.data.datasets[0].label = param;
        chart.update();
    }

    // -----------------------------
    // 🌪️ WIND COMPASS (VECTOR AVG)
    // -----------------------------
    let sinSum = 0;
    let cosSum = 0;

    data.forEach(d => {
        let rad = d.WindDirection * Math.PI / 180;
        sinSum += Math.sin(rad);
        cosSum += Math.cos(rad);
    });

    let avgDir = Math.atan2(sinSum, cosSum) * (180 / Math.PI);
    if (avgDir < 0) avgDir += 360;

    document.getElementById("compass").style.transform = `rotate(${avgDir}deg)`;
}

// -----------------------------
// 🔄 START LIVE
// -----------------------------
function startLive() {
    if (autoUpdate) clearInterval(autoUpdate);

    loadData(true);

    autoUpdate = setInterval(() => {
        loadData(true);
    }, 5000);
}

// -----------------------------
// ⛔ STOP LIVE
// -----------------------------
function stopLive() {
    if (autoUpdate) clearInterval(autoUpdate);
}

// -----------------------------
// 📥 CSV DOWNLOAD
// -----------------------------
function downloadCSV() {
    if (!chart) {
        alert("Load data first");
        return;
    }

    let labels = chart.data.labels;
    let values = chart.data.datasets[0].data;

    let csv = "Time,Value\n";

    for (let i = 0; i < labels.length; i++) {
        csv += `${labels[i]},${values[i]}\n`;
    }

    let blob = new Blob([csv], { type: "text/csv" });
    let url = URL.createObjectURL(blob);

    let a = document.createElement("a");
    a.href = url;
    a.download = "sensor_data.csv";
    a.click();
}