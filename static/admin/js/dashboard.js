(function () {
  "use strict";

  function renderDashboard() {
    var source = document.getElementById("admin-dashboard-data");
    if (!source || typeof window.echarts === "undefined") return;
    var data = JSON.parse(source.textContent);
    var axisColor = "#8b95a7";
    var gridColor = "#edf0f5";
    var primary = "#3559e0";
    var teal = "#14a890";
    var orange = "#f59e42";
    var charts = [];

    function init(id, option) {
      var node = document.getElementById(id);
      if (!node) return;
      var chart = window.echarts.init(node);
      chart.setOption(option);
      charts.push(chart);
    }

    init("user-growth-chart", {
      tooltip: { trigger: "axis" },
      grid: { top: 26, right: 18, bottom: 28, left: 42 },
      xAxis: { type: "category", boundaryGap: false, data: data.monthly.labels, axisLine: { lineStyle: { color: gridColor } }, axisLabel: { color: axisColor } },
      yAxis: { type: "value", minInterval: 1, splitLine: { lineStyle: { color: gridColor } }, axisLabel: { color: axisColor } },
      series: [{ name: "新增用户", type: "line", smooth: true, symbolSize: 8, data: data.monthly.values, lineStyle: { width: 3, color: primary }, itemStyle: { color: primary }, areaStyle: { color: "rgba(53,89,224,.12)" } }]
    });
    init("user-status-chart", {
      tooltip: { trigger: "item" }, legend: { bottom: 0, icon: "circle" },
      series: [{ type: "pie", radius: ["58%", "78%"], center: ["50%", "44%"], label: { show: false }, data: [{ value: data.status.active, name: "正常", itemStyle: { color: teal } }, { value: data.status.inactive, name: "停用", itemStyle: { color: "#d9dee8" } }] }]
    });
    init("order-trend-chart", {
      tooltip: { trigger: "axis" },
      legend: { top: 0, right: 10 },
      grid: { top: 42, right: 50, bottom: 28, left: 48 },
      xAxis: { type: "category", data: data.orders_monthly.labels, axisLine: { lineStyle: { color: gridColor } }, axisLabel: { color: axisColor } },
      yAxis: [{ type: "value", minInterval: 1, splitLine: { lineStyle: { color: gridColor } } }, { type: "value", axisLabel: { formatter: "¥{value}" }, splitLine: { show: false } }],
      series: [{ name: "订单数", type: "bar", data: data.orders_monthly.counts, barMaxWidth: 32, itemStyle: { color: primary, borderRadius: [5, 5, 0, 0] } }, { name: "交易额", type: "line", yAxisIndex: 1, smooth: true, data: data.orders_monthly.amounts, lineStyle: { width: 3, color: orange }, itemStyle: { color: orange } }]
    });
    init("order-status-chart", {
      tooltip: { trigger: "item" }, legend: { bottom: 0, type: "scroll" },
      series: [{ type: "pie", radius: ["42%", "72%"], center: ["50%", "43%"], label: { formatter: "{b}\n{c}" }, data: data.order_status }]
    });
    init("product-status-chart", {
      tooltip: { trigger: "axis" },
      grid: { top: 20, right: 20, bottom: 52, left: 42 },
      xAxis: { type: "category", data: data.product_status.labels, axisLabel: { color: axisColor, interval: 0, rotate: 22 } },
      yAxis: { type: "value", minInterval: 1, splitLine: { lineStyle: { color: gridColor } } },
      series: [{ type: "bar", data: data.product_status.values, barMaxWidth: 36, itemStyle: { color: teal, borderRadius: [5, 5, 0, 0] } }]
    });
    window.addEventListener("resize", function () {
      charts.forEach(function (chart) { chart.resize(); });
    });
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", renderDashboard);
  else renderDashboard();
})();
