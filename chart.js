
const ma_days = 60;

function pct_fmt(z, y) {
  if (!y)
    return '-';
  let pct = (z / y - 1) * 100;
  let cls = pct == 0 ? '' : (pct < 0 ? 'dec' : 'inc');
  let str = pct.toLocaleString('en-US', {signDisplay:'always', maximumFractionDigits:2});
  return `<span class="${cls}">${str}%</span>`;
}

function calculate_sma(data, idx, days, attr='close') {
  if (idx < days)
    return null;
  var sum = 0;
  for (var i=0; i<days; i++)
    sum += data[idx-1-i][attr];
  return sum / days;
}

function parse_data(data) {
  const high = data.map(x => x.high);
  const low = data.map(x => x.low);
  const hi = Math.max(...high);
  const lo = Math.min(...low);
  return [hi, lo];
}

function updateData(obj, kd_days=9, rsi_days=5) {

  for (var i=0; i<obj.data.length; i++) {
    var prev = i > 0 ? obj.data[i - 1] : null;
    var d = obj.data[i];

    // sma
    d.ma20 = calculate_sma(obj.data, i, 20);
    d.ma60 = calculate_sma(obj.data, i, 60);

    // KD
    if (i >= kd_days) {
      let flt = obj.data.slice(i - kd_days + 1, i + 1);
      let hi = Math.max(...flt.map(x => x.high));
      let lo = Math.min(...flt.map(x => x.low));
      let rsv = (d.close - lo) / (hi - lo) * 100
      d.k = prev.k * 2 / 3 + rsv / 3;
      d.d = prev.d * 2 / 3 + d.k / 3;
    } else {
      d.k = 50;
      d.d = 50;
    }

    // chg
    d.chg = prev ? d.close - prev.close : 0;

    // RSI
    if (i >= rsi_days) {
      d.avg_gain = prev.avg_gain * (rsi_days - 1) / rsi_days + (d.chg > 0 ? d.chg / rsi_days : 0);
      d.avg_loss = prev.avg_loss * (rsi_days - 1) / rsi_days + (d.chg < 0 ? -d.chg / rsi_days : 0);
      d.rsi = d.avg_gain / (d.avg_gain + d.avg_loss) * 100;
    } else {
      d.avg_gain = 0;
      d.avg_loss = 0;
      d.rsi = 50
    }

  }

}

function updateChart(obj) {
  const data = obj.data;
  const last = data[data.length - 1];
  const [hi, lo] = parse_data(data);
  var dp_pz = [];
  var dp_k = [];
  var dp_d = [];
  var stockChart = new CanvasJS.StockChart("chart", {
    theme: "light2",
    title: {
      text: `${obj.code} ${obj.name} $${last.close}`,
      fontSize: 30,
    },
    charts: [{
      toolTip: {
        shared: true,
        contentFormatter: function (e) {
          return `${e.entries[0].dataPoint.y}`;
        }
      },
      axisX: {
        lineThickness: 5,
        tickLength: 0,
        crosshair: {
          enabled: true,
          snapToDataPoint: true,
          valueFormatString: "YY/MM/DD"
        }
      },
      axisY: {
        crosshair: {
          enabled: true,
          snapToDataPoint: true
        },
        minimum: lo,
        maximum: hi,
      },
      legend: {
        verticalAlign: "top",
        horizontalAlign: "left",
        fontSize: 20,
      },
      data: [{
        name: "Price",
        yValueFormatString: "#,###.##",
        type: "line",
        dataPoints : dp_pz,
        color: "DodgerBlue"
      }]
    },
    {
      height: 200,
      title: {
        text: `K ${last.k.toFixed(2)}, D ${last.d.toFixed(2)}, RSI ${last.rsi.toFixed(2)}`,
      },
      toolTip: {
        shared: true,
        content: "{y}"
      },
      axisX: {
        crosshair: {
          enabled: true,
          snapToDataPoint: true,
          valueFormatString: "YY/MM/DD"
        }
      },
      axisY: {
        crosshair: {
          enabled: true,
          snapToDataPoint: true
        }
      },
      data: [{
        yValueFormatString: "#,###.##",
        name: "K",
        type: "line",
        dataPoints : dp_k,
        color: "DodgerBlue"
      },{
        yValueFormatString: "#,###.##",
        name: "D",
        type: "line",
        dataPoints : dp_d,
        color: "#E45EF3"
      }]
    }],
    navigator: {
      enabled: false
    }
  });

  // dp_price
  for (let d of data)
    dp_pz.push({x: new Date(d.date), y: Number(d.close)});

  // dp_k
  for (let d of data) {
    if (d.k > 80)
      dp_k.push({x: new Date(d.date), y: Number(d.k), markerColor: "green", markerSize: 5});
    else if (d.k < 20)
      dp_k.push({x: new Date(d.date), y: Number(d.k), markerColor: "red", markerSize: 5});
    else
      dp_k.push({x: new Date(d.date), y: Number(d.k)});
    dp_d.push({x: new Date(d.date), y: Number(d.d)});
  }

  stockChart.render();

  const ma_opts = {
    type: "line",
    showInLegend: true,
    yValueFormatString: "#,###.00",
    lineThickness: 2,
    lineDashType: "dash",
  };

  var dp_ma20 = data.map(x => ({x: new Date(x.date), y: x.ma20}));
  var dp_ma60 = data.map(x => ({x: new Date(x.date), y: x.ma60}));
  stockChart.charts[0].addTo("data", Object.assign({dataPoints: dp_ma20, name: "MA20", color:"#E45EF3"}, ma_opts))
  stockChart.charts[0].addTo("data", Object.assign({dataPoints: dp_ma60, name: "MA60", color:"#369B45"}, ma_opts))

  const pct_list = [30, 20, 10, -10, -20, -30];
  const pct_opts = {
    type: "line",
    showInLegend: true,
    yValueFormatString: "#,###.00",
    lineThickness: 1,
    lineDashType: "dash"
  };

  for (const pct of pct_list) {
    var vals = data.map(x => ({x: new Date(x.date), y: x.ma60 ? x.ma60 * (100 + pct) / 100 : null}));
    stockChart.charts[0].addTo("data", Object.assign({dataPoints: vals, name: `${pct}%`}, pct_opts))
  }

}

function updateResult(obj) {
  const data = obj.data;
  const cols = ['date', 'open', 'high', 'low', 'close', 'chg%', 'MA20', 'MA20%', 'MA60', 'MA60%', 'K', 'D', 'RSI'];
  const tail = 60;
  const start = Math.max(data.length - tail, 0);
  var text = '';

  text += '<table><tr><th>' + cols.join('</th><th>'); + '</tr>';

  for (var i=start; i<data.length; i++) {
    let d = data[i];
    let c = d.close;
    let y = i > 0 ? data[i-1].close : null;
    let vals = [d.date, d.open, d.high, d.low, c, pct_fmt(c, y),  d.ma20 ? d.ma20.toFixed(2):'-', pct_fmt(c, d.ma20), d.ma60 ? d.ma60.toFixed(2):'-', pct_fmt(c, d.ma60), d.k.toFixed(2), d.d.toFixed(2), d.rsi.toFixed(2)];
    text += '<tr><td>' + vals.join('</td><td>') + '</tr>';
  }

  text += '</table>'
  $('#result').html(text);
}

function parseJson(obj) {
  updateData(obj);
  updateChart(obj);
  updateResult(obj);
}

function onDocumentReady() {
  var api_url = 'load.py' + window.location.search + '&n=csv';
  $.getJSON(api_url, parseJson);
}
