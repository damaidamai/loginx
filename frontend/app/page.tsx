export default function Home() {
  return (
    <div className="min-h-screen bg-slate-50">
      <section className="mx-auto max-w-6xl px-6 pt-14 pb-12">
        <div className="grid gap-10 lg:grid-cols-[1.2fr_1fr] items-center">
          <div className="space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full bg-slate-900 text-slate-50 px-4 py-1 text-xs">
              <span className="size-2 rounded-full bg-emerald-400" />
              AI 驱动的弱口令自动化探测
            </div>
            <h1 className="text-4xl md:text-5xl font-semibold leading-tight text-slate-900">
              Loginx：让弱口令探测更快、更智能
            </h1>
            <p className="text-lg text-slate-600 max-w-2xl">
              只需输入登录页 URL，Loginx 自动完成页面解析、AI 识别字段、弱口令提交和请求模版提取。帮助安全团队更快判断可测性、创建任务并批量运行。
            </p>
            <div className="flex flex-wrap gap-3">
              <a
                href="/tasks/new"
                className="inline-flex items-center rounded-md bg-slate-900 px-5 py-3 text-slate-50 text-sm font-medium hover:bg-slate-800 transition-colors"
              >
                立即创建任务
              </a>
              <a
                href="/tasks"
                className="inline-flex items-center rounded-md border border-slate-300 px-5 py-3 text-sm font-medium text-slate-700 hover:bg-white transition-colors"
              >
                查看任务列表
              </a>
            </div>
            <div className="flex gap-6 text-sm text-slate-600">
              <div>
                <div className="text-2xl font-semibold text-slate-900">自动解析</div>
                <div>字段识别 + 请求模版提取</div>
              </div>
              <div>
                <div className="text-2xl font-semibold text-slate-900">AI 判定</div>
                <div>可行性、验证码、加密提示</div>
              </div>
              <div>
                <div className="text-2xl font-semibold text-slate-900">快速落地</div>
                <div>配置字典 / 固定值直接运行</div>
              </div>
            </div>
          </div>
          <div className="rounded-2xl border bg-white shadow-sm p-6">
            <div className="rounded-xl bg-slate-900 text-slate-50 p-5 mb-4">
              <div className="text-sm text-slate-300">探测流程</div>
              <ol className="mt-3 space-y-2 text-sm">
                <li>① 启动 Headless 浏览器加载页面</li>
                <li>② AI 识别用户名/密码/验证码字段</li>
                <li>③ 使用弱口令提交，提取登录请求模版</li>
                <li>④ 判断加密/验证码/限速，可行性打分</li>
              </ol>
            </div>
            <div className="space-y-3 text-sm text-slate-700">
              <div className="flex items-center justify-between rounded-lg border px-3 py-2">
                <span>字段识别</span>
                <span className="text-emerald-600 font-medium">自动完成</span>
              </div>
              <div className="flex items-center justify-between rounded-lg border px-3 py-2">
                <span>请求模版</span>
                <span className="text-emerald-600 font-medium">已生成</span>
              </div>
              <div className="flex items-center justify-between rounded-lg border px-3 py-2">
                <span>AI 可行性</span>
                <span className="text-amber-600 font-medium">实时评估</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="bg-white border-t">
        <div className="mx-auto max-w-6xl px-6 py-12">
          <h2 className="text-2xl font-semibold text-slate-900 mb-6">核心能力</h2>
          <div className="grid gap-4 md:grid-cols-3">
            {[
              {
                title: "页面深度采集",
                desc: "截图、HTML快照、Console、网络请求抓取，完整还原页面状态。",
              },
              {
                title: "主动弱口令探测",
                desc: "自动填充弱口令提交，多次请求探测限速、验证码强度与加密提示。",
              },
              {
                title: "请求模版提取",
                desc: "捕获登录请求，解析 URL/Headers/Body，并标注字段角色，直接复用。",
              },
            ].map((item) => (
              <div key={item.title} className="rounded-xl border bg-slate-50 p-5 shadow-sm">
                <div className="text-lg font-semibold text-slate-900">{item.title}</div>
                <p className="mt-2 text-sm text-slate-600">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
