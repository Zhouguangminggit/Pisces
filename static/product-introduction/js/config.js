/**
 * 叠鱼产品宣传页 — 配置文件
 * =====================================
 * 所有内容均可在此处修改，无需改动 HTML/JS 文件。
 * 图片资源请放置在 assets/ 目录下，并在此处填写文件名。
 */
const CONFIG = {

  /* ───────── 站点基础信息 ───────── */
  site: {
    name: "叠鱼",
    slogan: "越叠越便宜",
    logo: "assets/logo.png",      /* 左上角 & 底部引用的 Logo */
    loginUrl: "/accounts/login/",
    docsUrl:  "https://github.com/Zhouguangminggit/Pisces-business"
  },

  /* ───────── 右侧客服入口 ───────── */
  support: {
    icon:  "💬",
    label: "联系客服",
    qrImage: "assets/qr-wechat.jpg",
    qrLabel: "作者微信"
  },

  /* ───────── 导航栏链接 ───────── */
  navbar: {
    links: [
      { label: "产品特色", href: "#modules" },
      { label: "功能演示", href: "#video"   },
      { label: "多端预览", href: "#design"  },
      { label: "开始捡漏", href: "/accounts/login/" }
    ]
  },

  /* ───────── Hero / Title 板块 ───────── */
  title: {
    badge:           "🛒 让残次品也有价值",
    headline:        "越叠越便宜",
    headlineAccent:  "三手起售，几毛钱也能淘好物",
    subline:         "消费降级时代，让每一分钱都花得值",
    desc:            "叠鱼是国内首家专注于三手及以上残次品交易的平台。我们严格筛选入驻商品，只接受真实瑕疵品，强制透明标注缺陷，让价格敏感用户以极致低价满足基本需求。"
  },

  /* ───────── Design / 多端预览板块 ───────── */
  design: {
    label:    "多端全覆盖",
    title:    "随时随地，想捡就捡",
    subtitle: "Web 端、App、小程序全平台覆盖，让你不错过任何一件超值残次品",
    tabs: [
      {
        label: "Web 端",
        icon:  "🖥️",
        image: "assets/design-web.png",
        desc:  "功能完整的 Web 交易平台，支持商品浏览、搜索筛选、发布上架、订单管理、售后处理等全链路交易体验。"
      },
      {
        label: "App",
        icon:  "📱",
        image: "assets/design-app.png",
        desc:  "原生 App 体验，实时消息推送，随时随地浏览和发布商品，支持拍照上传瑕疵图片。"
      },
      {
        label: "后台管理",
        icon:  "⚙️",
        image: "assets/design-admin.png",
        desc:  "强大的运营后台管理系统，数据看板、用户管理、商品审核、订单处理一站式搞定。"
      }
    ]
  },

  /* ───────── Video / 演示板块 ───────── */
  video: {
    leftTitle: {
      title:    "叠鱼",
      subtitle: "极致低价的N手残次品交易平台"
    },
    title:        "3 分钟启动项目",
    brief:        "从环境准备到服务运行，完整演示叠鱼项目的本地启动流程。",
    videoSrc:     "assets/vedio.mov",
    videoPoster:  "assets/vedio-poster.png",
    details: [
      { icon: "🐍", title: "环境准备",  desc: "Python 3.10～3.13 + uv，本地默认 SQLite，生产支持 MySQL 8 + Redis 6+。" },
      { icon: "📦", title: "安装依赖",   desc: "uv sync --all-groups --locked 一键安装所有运行时与开发依赖。" },
      { icon: "🗄️", title: "初始化数据",  desc: "migrate 创建数据表，createsuperuser 创建管理员账号。" },
      { icon: "🚀", title: "启动服务",   desc: "runserver 本地运行，访问 127.0.0.1:8000 即可开始使用。" }
    ]
  },
  /* ───────── Module / 功能模块板块 ───────── */
  modules: {
    label:    "核心模块",
    title:    "十大模块，构建完整交易闭环",
    subtitle: "覆盖用户、商品、交易、售后、运营全链路，打造专业的残次品交易平台",
    items: [
      {
        icon:  "👤",
        title: "用户体系",
        tag:   "User",
        desc:  "注册登录、实名认证、信用评分、账号安全管理，构建可信交易环境。"
      },
      {
        icon:  "📦",
        title: "商品模块",
        tag:   "Product",
        desc:  "商品发布、编辑、上架审核、瑕疵标注、分类管理，全流程商品生命周期管理。"
      },
      {
        icon:  "🛒",
        title: "交易订单",
        tag:   "Trade",
        desc:  "购物车、下单结算、支付对接、订单跟踪，完整的交易闭环体验。"
      },
      {
        icon:  "💬",
        title: "消息通知",
        tag:   "Message",
        desc:  "IM 即时聊天、系统通知、交易提醒、活动推送，买卖双方沟通无障碍。"
      },
      {
        icon:  "🔖",
        title: "标签体系",
        tag:   "Tag",
        desc:  "瑕疵类型标签、商品属性标签、等级标签，标准化标签让筛选更精准。"
      },
      {
        icon:  "🔍",
        title: "推荐搜索",
        tag:   "Search",
        desc:  "关键词搜索、多维筛选、排序推荐、猜你喜欢，快速发现心仪商品。"
      },
      {
        icon:  "📊",
        title: "运营管理",
        tag:   "Operation",
        desc:  "Banner 配置、专区推荐、公告管理、数据看板配置，运营工具一应俱全。"
      },
      {
        icon:  "📈",
        title: "数据统计",
        tag:   "Data",
        desc:  "用户增长、交易趋势、类目占比、GMV 分析，用数据驱动运营决策。"
      },
      {
        icon:  "❓",
        title: "帮助中心",
        tag:   "FAQ",
        desc:  "FAQ 分类管理、平台规则说明、新用户引导，降低用户使用门槛。"
      }
    ]
  },

  /* ───────── 项目详细介绍 ───────── */
  about: {
    title:    "关于叠鱼",
    subtitle: "是兄弟就来叠一下～",
    paragraphs: [
      "叠鱼基于 Django 4.2 + Celery + Redis 构建，统一了工程结构、认证授权、异步任务、后台管理和部署约定，帮助开发者快速落地电商、内容、运营等业务系统。",
      "项目采用 uv 进行依赖管理，使用 Ruff、mypy、pytest 保证代码质量，并通过 MkDocs Material 持续沉淀业务文档。无论是个人学习、毕业设计还是企业原型，叠鱼都能提供开箱即用的基础能力。"
    ],
    features: [
      { icon: "🚀", title: "快速启动", desc: "本地快速启动，Docker 一键生产部署" },
      { icon: "🔐", title: "统一认证", desc: "基于 allauth 的注册、登录、验证与权限体系" },
      { icon: "⚡", title: "异步任务", desc: "Celery + Redis 支撑消息、通知与定时任务" },
      { icon: "🎨", title: "现代后台", desc: "Unfold 主题提供清晰、可扩展的管理界面" }
    ]
  },

  /* ───────── 媒体渠道 ───────── */
  channels: {
    title:    "关注我们",
    subtitle: "在更多平台发现 叠鱼 的最新动态与使用技巧",
    items: [
      {
        name:     "小红书",
        handle:   "@叠鱼",
        icon:     "assets/red-book.svg",
        color:    "#FF2442",
        url:      "https://www.xiaohongshu.com/explore/6a535ffc000000001101b119",  /* TODO: 替换为真实小红书主页链接 */
        isQr:     false
      },
      {
        name:     "抖音",
        handle:   "@叠鱼",
        icon:     "assets/tiktok.svg",
        color:    "#000000",
        url:      "#",  /* TODO: 替换为真实抖音主页链接 */
        isQr:     false
      },
      {
        name:     "Bilibili",
        handle:   "@叠鱼官方",
        icon:     "assets/Bilibili.svg",
        color:    "#00A1D6",
        url:      "#",  /* TODO: 替换为真实 B 站空间链接 */
        isQr:     false
      },
      {
        name:     "公众号",
        handle:   "叠鱼官方",
        icon:     "assets/gongzhonghao.svg",
        color:    "#07C160",
        url:      "#",
        qrImage:  "assets/qr-wechat.jpg",  /* TODO: 替换为公众号二维码 */
        qrLabel:  "微信公众号",
        isQr:     true
      }
    ]
  },

  /* ───────── Footer / 引流板块 ───────── */
  footer: {
    slogan:  "越叠越便宜 — 让每一分钱都花得值",
    license: "叠鱼产品团队 · 版权所有",
    author: {
      name:  "叠鱼产品团队",
      email: ""
    },
    links: [
      { label: "用户协议",  href: "#" },
      { label: "隐私政策",  href: "#" },
      { label: "平台规则",  href: "#" },
      { label: "联系客服",  href: "#" }
    ],
    social: {
      wechat:  "",
      qq:      "",
      wxGroup: ""
    },
    qrcodes: [
      { label: "作者微信", image: "assets/qr-wechat.jpg"  },
      { label: "交流群",   image: "assets/qr-wechat.jpg" }
    ]
  }

};
