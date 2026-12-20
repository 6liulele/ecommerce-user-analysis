(function () {
  'use strict';

  // 和 matplotlib 那边保持同一套颜色，网页和导出的 PNG 看起来才是一家人
  var C = {
    primary: '#2b7bba',
    secondary: '#8faadc',
    accent: '#d9534f',
    levels: ['#2e7d32', '#7cb342', '#fbc02d', '#ef6c00', '#c62828', '#9e9e9e'],
    slots: ['#9ecae1', '#4292c6', '#08519c'],
    category: ['#5b9bd5', '#ed7d31', '#a5a5a5', '#ffc000', '#70ad47'],
    gender: ['#4472c4', '#ed7d31']
  };

  var charts = {};

  function $(id) { return document.getElementById(id); }

  // ---------- 格式化 ----------
  function fmtInt(n) { return Number(n).toLocaleString('zh-CN'); }
  function fmtMoney(n) {
    return '¥' + Number(n).toLocaleString('zh-CN', { maximumFractionDigits: 0 });
  }
  function pct(v) { return (Number(v) * 100).toFixed(1) + '%'; }

  // ---------- 画图的小工具 ----------
  function draw(id, option) {
    var el = $(id);
    if (!el) return;
    var chart = charts[id] || echarts.init(el);
    charts[id] = chart;
    chart.setOption(option, true);  //setOption:设置图表配置  true代表清除旧的配置
  }

  var AXIS_LINE = { lineStyle: { color: '#d8dde8' } };
  var SPLIT = { lineStyle: { color: '#eef1f6' } };

  // ---------- 1. DAU ----------
  function renderDau(rows) {  //render:渲染
    var dates = rows.map(function (r) { return r.date; });
    var values = rows.map(function (r) { return r.value; });
    draw('c-dau', {
      tooltip: {  //鼠标悬停时弹出的小浮层
        trigger: 'axis',  //axis:靠近整条轴线时弹出  item:指到某个图形时弹出
        formatter: function (p) { return p[0].axisValue + '<br/>活跃用户：' + p[0].data + ' 人'; }  //简例formatter: '{b}: {c} 条 ({d}%)' :内容格式化 {a}:Series名称,{b}:数据项名称,{c}:数值,{d}:百分比(仅饼图)
      },
      grid: { left: 52, right: 40, top: 26, bottom: 58 }, //grid:绘图区,字典中的数据表示canvas的留白
      xAxis: {
        type: 'category', //category:类目轴  value:数值轴
        name: '日期',
        data: dates,
        axisLine: AXIS_LINE,
        axisLabel: { fontSize: 10, formatter: function (v) { return v.slice(5); } }
      },
      yAxis: { type: 'value', name: '人', nameTextStyle: { fontSize: 11 }, splitLine: SPLIT },
      dataZoom: [
          { type: 'inside' },                         //设置鼠标滚轮缩放(在图上)
          { type: 'slider', height: 16, bottom: 8 }   //设置底部可视滑块
      ],
      series: [{
        type: 'line', //line:折线/曲线  bar:柱子/条子   bie:饼/环
        data: values,
        smooth: true, //平滑曲线(false是折线)
        showSymbol: false,  //数据点的小圆圈是否显示
        lineStyle: { color: C.primary, width: 1.6 },  //线的颜色和粗细
      }]
    });
  }

  // ---------- 2. 行为构成 ----------
  function renderActions(rows) {
    draw('c-action', {
      tooltip: { trigger: 'item', formatter: '{b}：{c} 条（{d}%）' },
      legend: { bottom: 0, icon: 'circle', itemWidth: 9, itemHeight: 9, textStyle: { fontSize: 11 } },
      series: [{
        type: 'pie',
        radius: ['40%', '66%'], //两个数据:环形图  一个数据:实心饼
        center: ['50%', '44%'], //圆心在画布中的位置
        data: rows.map(function (r) { return { name: r.action_cn, value: r.count }; }),
        label: { formatter: '{b}\n{d}%', fontSize: 11 },
        itemStyle: { borderColor: '#fff', borderWidth: 2 }
      }]
    });
  }

  // ---------- 3. 时段占比（峰值外移） ----------
  function renderSlots(rows) {
    var data = rows.map(function (r, i) {
      return {
        name: r.slot,
        value: Number(r.daily_mean.toFixed(1)),
        itemStyle: { color: C.slots[i % C.slots.length] }
      };
    });
    draw('c-slot', {
      tooltip: {
        trigger: 'item',
        formatter: function (p) {
          var r = rows[p.dataIndex];
          return p.name + '<br/>日均在线：' + r.daily_mean + ' 人<br/>单日最高：' + r.daily_max + ' 人';
        }
      },
      series: [{
        type: 'pie',
        radius: ['38%', '64%'],
        center: ['50%', '46%'],
        selectedMode: 'single', //点击交互  single:只能选一块图,multiple:可以多选,false:点击不会产生反应
        selectedOffset: 12,     //被选中的那块扇形沿半径方向向外平移像素
        data: data,
        label: { formatter: '{b}\n{c} 人', fontSize: 10.5 },
        itemStyle: { borderColor: '#fff', borderWidth: 2 }
      }]
    });
  }

  // ---------- 4. RFM 分层 ----------
  function renderRfm(rows) {
    draw('c-rfm', {
      tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },  //axisPointer:鼠标位置可视化(和图交互) shadow:列或行的背景阴影整块亮,cross:十字准星横竖两条线跟着鼠标,line:一条竖线跟着鼠标
      grid: { left: 46, right: 16, top: 26, bottom: 62 },
      xAxis: {
        type: 'category',
        data: rows.map(function (r) { return r.level.replace('用户', ''); }),
        axisLine: AXIS_LINE,
        axisLabel: { fontSize: 10, interval: 0, rotate: 16 }
      },
      yAxis: { type: 'value', name: '人', nameTextStyle: { fontSize: 11 }, splitLine: SPLIT },
      series: [{
        type: 'bar',
        barWidth: '52%',  //柱子宽度占比
        data: rows.map(function (r, i) { return { value: r.users, itemStyle: { color: C.levels[i % C.levels.length] } }; }),
        label: { show: true, position: 'top', fontSize: 10, formatter: '{c}' }
      }]
    });
  }

  // ---------- 5. 品类 ----------
  function renderCategory(rows) {
    if (!rows.length) return;
    var sorted = rows.slice().sort(function (a, b) { return a['消费金额'] - b['消费金额']; });
    draw('c-cat', {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        formatter: function (p) {
          var r = sorted[p[0].dataIndex];
          return r.category + '<br/>金额：' + fmtMoney(r['消费金额']) + '（' + pct(r['金额占比']) + '）'
            + '<br/>购买次数：' + r['购买次数'] + '<br/>购买人数：' + r['购买人数'] + ' 人';
        }
      },
      grid: { left: 84, right: 62, top: 16, bottom: 26 },
      xAxis: { type: 'value', splitLine: SPLIT, axisLabel: { fontSize: 10, formatter: function (v) { return v / 1000 + 'k'; } } },
      yAxis: { type: 'category', data: sorted.map(function (r) { return r.category; }), axisLine: AXIS_LINE, axisLabel: { fontSize: 11 } },
      series: [{
        type: 'bar',
        barWidth: '56%',
        data: sorted.map(function (r, i) { return { value: r['消费金额'], itemStyle: { color: C.category[i % C.category.length] } }; }),
        label: { show: true, position: 'right', fontSize: 10, formatter: function (p) { return pct(sorted[p.dataIndex]['金额占比']); } }
      }]
    });
  }

  // ---------- 6. 地区 ----------
  function renderRegion(rows) {
    var sorted = rows.slice().sort(function (a, b) { return a.amount - b.amount; });
    var max = sorted[sorted.length - 1].amount;
    draw('c-region', {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        formatter: function (p) {
          var r = sorted[p[0].dataIndex];
          return r.region + '<br/>消费金额：' + fmtMoney(r.amount) + '（' + pct(r.amount_ratio) + '）'
            + '<br/>行为记录：' + fmtInt(r.records) + ' 条<br/>购买笔数：' + r.buy_records + '<br/>客单价：' + fmtMoney(r.aov);
        }
      },
      grid: { left: 58, right: 66, top: 14, bottom: 22 },
      xAxis: { type: 'value', splitLine: SPLIT, axisLabel: { fontSize: 10, formatter: function (v) { return v / 10000 + '万'; } } },
      yAxis: { type: 'category', data: sorted.map(function (r) { return r.region; }), axisLine: AXIS_LINE, axisLabel: { fontSize: 10.5 } },
      series: [{
        type: 'bar',
        barWidth: '58%',
        data: sorted.map(function (r) {
          var t = max ? r.amount / max : 0;
          return { value: r.amount, itemStyle: { color: 'rgba(43,123,186,' + (0.28 + 0.62 * t).toFixed(2) + ')' } };
        }),
        label: { show: true, position: 'right', fontSize: 9.5, formatter: function (p) { return fmtInt(sorted[p.dataIndex].amount); } }
      }]
    });
  }

  // ---------- 7. 购买次数（柱 + 折线双轴） ----------
  function renderFreq(rows) {
    draw('c-freq', {
      tooltip: { trigger: 'axis', axisPointer: { type: 'cross' } },
      legend: { top: 0, right: 4, icon: 'roundRect', itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11 } },
      grid: { left: 46, right: 52, top: 34, bottom: 40 },
      xAxis: { type: 'category', data: rows.map(function (r) { return r.freq; }), axisLine: AXIS_LINE, axisLabel: { fontSize: 10.5 } },
      yAxis: [
        { type: 'value', name: '人数', nameTextStyle: { fontSize: 10 }, splitLine: SPLIT },
        { type: 'value', name: '人均消费(元)', nameTextStyle: { fontSize: 10 }, splitLine: { show: false } }
      ],
      series: [
        {
          name: '人数', type: 'bar', barWidth: '46%',
          data: rows.map(function (r) { return r.users; }),
          itemStyle: { color: C.secondary },
          label: { show: true, position: 'top', fontSize: 10, formatter: '{c}' }
        },
        {
          name: '人均消费', type: 'line', yAxisIndex: 1, smooth: true,
          data: rows.map(function (r) { return Math.round(r.spend_mean); }),
          lineStyle: { color: C.accent, width: 2 },
          itemStyle: { color: C.accent },
          label: { show: true, position: 'top', fontSize: 9.5, color: C.accent, formatter: '{c}' }
        }
      ]
    });
  }

  // ---------- 8. 性别 ----------
  function renderGender(rows) {
    draw('c-gender', {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        formatter: function (p) {
          var r = rows[p[0].dataIndex];
          return r['性别'] + '<br/>消费总额：' + fmtMoney(r['消费总额'])
            + '<br/>购买人数：' + r['购买人数'] + ' 人'
            + '<br/>人均消费：' + fmtMoney(r['人均消费']);
        }
      },
      grid: { left: 66, right: 20, top: 22, bottom: 34 },
      xAxis: { type: 'category', data: rows.map(function (r) { return r['性别']; }), axisLine: AXIS_LINE, axisLabel: { fontSize: 12 } },
      yAxis: { type: 'value', name: '元', nameTextStyle: { fontSize: 10 }, splitLine: SPLIT },
      series: [{
        type: 'bar',
        barWidth: '40%',
        data: rows.map(function (r, i) { return { value: r['消费总额'], itemStyle: { color: C.gender[i % C.gender.length] } }; }),
        label: { show: true, position: 'top', fontSize: 10.5, formatter: function (p) { return fmtInt(p.value); } }
      }]
    });
  }

  // ---------- 顶部 KPI ----------
  function renderKpi(data) {
    var k = data.kpi;
    var cards = [
      ['有效行为记录', fmtInt(k.records) + ' 条', ''],
      ['用户数', fmtInt(k.users) + ' 人', ''],
      ['覆盖天数', fmtInt(k.days) + ' 天', ''],
      ['购买记录', fmtInt(k.buy_records) + ' 笔', ''],
      ['消费总额', fmtMoney(k.amount), 'accent']
    ];
    $('kpi-row').innerHTML = cards.map(function (c) {
      return '<div class="kpi"><div class="label">' + c[0] + '</div>'
        + '<div class="value ' + c[2] + '">' + c[1] + '</div></div>';
    }).join('');

    $('meta').textContent = '数据范围 ' + data.range.start + ' ~ ' + data.range.end
      + ' · 更新于 ' + data.meta.refreshed_at
      + ' · 本次计算 ' + data.meta.elapsed + ' 秒';
    $('foot-meta').textContent = '已计算 ' + data.meta.runs + ' 次';

    $('conclusions').innerHTML = data.conclusions.map(function (s) {
      return '<li>' + s + '</li>';
    }).join('');
  }

  // ---------- 图片墙 ----------
  function renderGallery(items) {
    $('gallery').innerHTML = items.map(function (it) {
      return '<figure><img src="' + it.url + '" alt="' + it.title + '" loading="lazy">'
        + '<figcaption>' + it.title + '</figcaption></figure>';
    }).join('');
  }

  // ---------- 大图预览 ----------
  function setupZoom() {
    var box = document.createElement('div');
    box.id = 'zoom';
    box.innerHTML = '<img alt="">';
    document.body.appendChild(box);
    box.addEventListener('click', function () { box.classList.remove('show'); });
    $('gallery').addEventListener('click', function (e) {
      if (e.target.tagName !== 'IMG') return;
      box.querySelector('img').src = e.target.src;
      box.classList.add('show');
    });
  }

  // ---------- 拉数据 ----------
  function getJson(url) {
    return fetch(url).then(function (r) {
      if (!r.ok) throw new Error(url + ' -> ' + r.status);
      return r.json();
    });
  }

  function getText(url) {
    return fetch(url).then(function (r) { return r.ok ? r.text() : ''; });
  }

  function load() {
    return Promise.all([
      getJson('/api/summary'),
      getJson('/api/dau'),
      getJson('/api/actions'),
      getJson('/api/slots'),
      getJson('/api/rfm'),
      getJson('/api/frequency'),
      getJson('/api/charts'),
      getText('/api/report')
    ]).then(function (res) {
      renderKpi(res[0]);
      renderDau(res[1]);
      renderActions(res[2]);
      renderSlots(res[3]);
      renderRfm(res[4]);
      renderFreq(res[5]);
      renderGallery(res[6]);
      $('report').textContent = res[7];
    }).then(function () {
      // 品类和地区各自独立，失败也不影响其它图
      return Promise.all([
        getJson('/api/category').then(renderCategory).catch(function () {}),
        getJson('/api/region').then(renderRegion).catch(function () {}),
        getJson('/api/gender').then(renderGender).catch(function () {})
      ]);
    });
  }

  // ---------- 重新计算 ----------
  function setupRefresh() {
    var btn = $('refresh');
    btn.addEventListener('click', function () {
      btn.disabled = true;
      btn.textContent = '计算中…';
      fetch('/api/refresh', { method: 'POST' })
        .then(function (r) { return r.json(); })
        .then(load)
        .catch(function (e) { alert('重新计算失败：' + e.message); })
        .then(function () {
          btn.disabled = false;
          btn.textContent = '重新计算';
        });
    });
  }

  // ---------- 窗口变化时重排 ----------
  var resizeTimer = null;
  window.addEventListener('resize', function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () {
      Object.keys(charts).forEach(function (id) { charts[id].resize(); });
    }, 160);
  });

  setupZoom();
  setupRefresh();
  load().catch(function (e) {
    $('meta').textContent = '加载失败：' + e.message + '（服务端是否已启动？）';
  });
})();