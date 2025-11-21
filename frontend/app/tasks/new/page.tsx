"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import api from "@/lib/api"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Loader2 } from "lucide-react"

export default function NewTaskPage() {
    const [url, setUrl] = useState("")
    const [loading, setLoading] = useState(false)
    const [probeResult, setProbeResult] = useState<any>(null)
    const [fields, setFields] = useState<any[]>([])
    const [config, setConfig] = useState<any>({
        concurrency: 1,
        strategy: "spray", // spray | brute
        username_dict: "default_users.txt",
        password_dict: "default_passwords.txt"
    })
    const router = useRouter()

    const handleProbe = async () => {
        if (!url) return
        setLoading(true)
        try {
            const res = await api.post("/api/probe/", { url })
            setProbeResult(res.data)
            const enrichedFields = (res.data.detected_fields || []).map((f: any) => {
                let fillMode = "fixed"
                if (f.role === "username") fillMode = "username_dict"
                if (f.role === "password") fillMode = "password_dict"
                if (f.role === "captcha") fillMode = "captcha_empty"
                return { ...f, fillMode, fixedValue: "" }
            })
            setFields(enrichedFields)
        } catch (error) {
            console.error("探测失败", error)
            alert("探测失败，请查看控制台。")
        } finally {
            setLoading(false)
        }
    }

    const handleFieldModeChange = (index: number, value: string) => {
        const newFields = [...fields]
        newFields[index] = { ...newFields[index], fillMode: value }
        setFields(newFields)
    }

    const handleFieldFixedChange = (index: number, value: string) => {
        const newFields = [...fields]
        newFields[index] = { ...newFields[index], fixedValue: value }
        setFields(newFields)
    }

    const handleSubmit = async () => {
        if (!url || !probeResult) return

        // Merge login template into config for downstream tasks
        const configWithTemplate = { ...config }
        if (probeResult?.login_template) {
            configWithTemplate.login_template = probeResult.login_template
        }
        configWithTemplate.field_fillings = fields.map((f) => ({
            role: f.role,
            selector: f.selector,
            fill_mode: f.fillMode,
            fixed_value: f.fixedValue || null,
        }))

        const payload = {
            url: url,
            status: "pending",
            config_obj: configWithTemplate,
            probe_result: {
                ...probeResult,
                detected_fields: fields // Use edited fields
            }
        }

        try {
            await api.post("/api/tasks/", payload)
            router.push("/tasks")
        } catch (error) {
            console.error("创建任务失败", error)
            alert("创建任务失败")
        }
    }

    return (
        <div className="max-w-6xl mx-auto py-10 px-4 lg:px-0 space-y-6">
            <div className="flex flex-col gap-2">
                <p className="text-xs uppercase tracking-wide text-slate-500">任务向导</p>
                <h1 className="text-3xl font-semibold text-slate-900">创建新任务</h1>
                <p className="text-sm text-slate-600">输入登录页 URL，自动完成字段识别、弱口令探测和请求模版提取。</p>
            </div>

            <div className="grid gap-6">
                {/* Step 1: URL Input */}
                <Card>
                    <CardHeader>
                        <CardTitle>步骤 1: 目标 URL</CardTitle>
                    </CardHeader>
                    <CardContent className="flex gap-4 flex-col sm:flex-row">
                        <Input
                            placeholder="https://example.com/login"
                            value={url}
                            onChange={(e) => setUrl(e.target.value)}
                        />
                        <Button onClick={handleProbe} disabled={loading} className="whitespace-nowrap">
                            {loading && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
                            探测
                        </Button>
                    </CardContent>
                </Card>

                {/* Step 2: Probe Result & Field Editing */}
                {probeResult && (
                    <Card>
                        <CardHeader>
                            <CardTitle>步骤 2: 探测结果与字段配置</CardTitle>
                        </CardHeader>
                        <CardContent className="space-y-8">
                            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                                <div>
                                    <h3 className="font-semibold mb-2">页面截图</h3>
                                    {probeResult.screenshot && (
                                        <img src={probeResult.screenshot} alt="页面截图" className="border rounded shadow-sm max-w-full" />
                                    )}
                                </div>
                                <div className="space-y-3">
                                    <div>
                                        <h3 className="font-semibold mb-1">分析结果</h3>
                                        <p><strong>可行性:</strong> {probeResult.feasibility_level}</p>
                                    </div>
                                    {probeResult.active_probe && probeResult.active_probe.logs && (
                                        <div className="space-y-2 text-sm">
                                            <strong>主动探测详情:</strong>
                                            <div className="grid grid-cols-2 gap-2 bg-slate-50 p-2 rounded">
                                                <div>
                                                    <span className="text-gray-500">加密提交:</span>
                                                    <span className={probeResult.active_probe.encryption_detected ? "ml-2 text-amber-600 font-medium" : "ml-2 text-green-600"}>
                                                        {probeResult.active_probe.encryption_detected ? "是 (需处理)" : "否 (明文)"}
                                                    </span>
                                                </div>
                                                <div>
                                                    <span className="text-gray-500">速率限制:</span>
                                                    <span className={probeResult.active_probe.rate_limit_detected ? "ml-2 text-red-600 font-medium" : "ml-2 text-green-600"}>
                                                        {probeResult.active_probe.rate_limit_detected ? "检测到" : "未检测到"}
                                                    </span>
                                                </div>
                                                <div>
                                                    <span className="text-gray-500">验证码:</span>
                                                    <span className={probeResult.active_probe.captcha_detected ? "ml-2 text-amber-600 font-medium" : "ml-2 text-gray-600"}>
                                                        {probeResult.active_probe.captcha_detected ? "检测到" : "未检测到"}
                                                    </span>
                                                </div>
                                                <div>
                                                    <span className="text-gray-500">验证码绕过:</span>
                                                    <span className="ml-2 text-gray-600">
                                                        {probeResult.active_probe.captcha_detected
                                                            ? (probeResult.active_probe.captcha_bypass_success ? "成功" : "失败/未知")
                                                            : "N/A"}
                                                    </span>
                                                </div>
                                            </div>
                                            <div className="mt-1">
                                                <span className="text-gray-500">探测日志:</span>
                                                <pre className="bg-slate-100 p-2 rounded text-xs mt-1 overflow-auto max-h-20">
                                                    {probeResult.active_probe.logs.join("\n")}
                                                </pre>
                                            </div>
                                        </div>
                                    )}

                                    {(probeResult.console_logs || probeResult.network_logs || probeResult.html) && (
                                        <div className="space-y-3">
                                            {probeResult.console_logs && probeResult.console_logs.length > 0 && (
                                                <div>
                                                    <strong>Console 日志:</strong>
                                                    <pre className="bg-slate-100 p-2 rounded text-xs mt-1 overflow-auto max-h-40">
                                                        {probeResult.console_logs.map((log: any, idx: number) => `[${log.type}] ${log.text}`).join("\n")}
                                                    </pre>
                                                </div>
                                            )}
                                            {probeResult.network_logs && probeResult.network_logs.length > 0 && (
                                                <div>
                                                    <strong>网络请求 (前 10 条):</strong>
                                                    <div className="bg-slate-100 p-2 rounded text-xs mt-1 overflow-auto max-h-40 space-y-1">
                                                        {probeResult.network_logs.slice(0, 10).map((log: any, idx: number) => (
                                                            <div key={idx} className="break-all">
                                                                <div className="font-medium">
                                                                    {log.status} {log.resource_type}
                                                                </div>
                                                                <div className="text-[11px] text-gray-600">{log.url}</div>
                                                                {log.body_snippet && (
                                                                    <details className="mt-1">
                                                                        <summary className="cursor-pointer text-[11px] text-gray-500">响应片段</summary>
                                                                        <pre className="bg-white rounded p-1 mt-1 text-[11px] whitespace-pre-wrap max-h-24 overflow-auto">{log.body_snippet}</pre>
                                                                    </details>
                                                                )}
                                                            </div>
                                                        ))}
                                                    </div>
                                                </div>
                                            )}
                                            {probeResult.html && (
                                                <div>
                                                    <strong>HTML 快照 (截断):</strong>
                                                    <pre className="bg-slate-100 p-2 rounded text-xs mt-1 overflow-auto max-h-40 whitespace-pre-wrap">
                                                        {probeResult.html.slice(0, 2000)}
                                                        {probeResult.html.length > 2000 ? "\n...[truncated]" : ""}
                                                    </pre>
                                                </div>
                                            )}
                                        </div>
                                    )}

                                    {probeResult.llm_analysis && probeResult.llm_analysis.llm_enabled && (
                                        <div className="space-y-1">
                                            <strong>AI 深度分析:</strong>
                                            <pre className="bg-slate-100 p-2 rounded text-xs mt-1 overflow-auto max-h-60 whitespace-pre-wrap">
                                                {probeResult.llm_analysis.analysis}
                                            </pre>
                                        </div>
                                    )}
                                </div>
                            </div>

                            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                                <div>
                                    <h3 className="font-semibold mb-2">检测到的字段（请选择填充方式）</h3>
                                    <div className="space-y-3">
                                        {fields.map((field, index) => (
                                            <div key={index} className="space-y-1 border rounded-md p-3 bg-white">
                                                <div className="flex items-center gap-3 text-sm">
                                                    <span className="font-medium capitalize w-24">{field.role || "unknown"}</span>
                                                    <span className="text-gray-500 truncate" title={field.selector}>{field.selector}</span>
                                                </div>
                                                <div className="flex gap-2 items-center">
                                                    <select
                                                        className="flex h-10 w-64 items-center justify-between rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2"
                                                        value={field.fillMode}
                                                        onChange={(e) => handleFieldModeChange(index, e.target.value)}
                                                    >
                                                        <option value="username_dict">使用用户名字典</option>
                                                        <option value="password_dict">使用密码字典</option>
                                                        <option value="captcha_empty">验证码留空/人工处理</option>
                                                        <option value="fixed">固定值</option>
                                                    </select>
                                                    {field.fillMode === "fixed" && (
                                                        <Input
                                                            placeholder="固定值"
                                                            value={field.fixedValue || ""}
                                                            onChange={(e) => handleFieldFixedChange(index, e.target.value)}
                                                        />
                                                    )}
                                                </div>
                                            </div>
                                        ))}
                                        {fields.length === 0 && (
                                            <p className="text-sm text-gray-500">未检测到字段，可返回输入其他 URL 重新探测。</p>
                                        )}
                                    </div>
                                </div>

                                {probeResult.login_template && (
                                    <div className="space-y-2">
                                        <h3 className="font-semibold mb-2">登录请求模版</h3>
                                        <div className="bg-slate-50 p-4 rounded border space-y-2 text-sm">
                                            <div><strong>URL:</strong> {probeResult.login_template.url}</div>
                                            <div><strong>Method:</strong> {probeResult.login_template.method}</div>
                                            <div>
                                                <strong>Headers:</strong>
                                                <pre className="bg-white mt-1 p-2 rounded text-xs overflow-auto max-h-40">{JSON.stringify(probeResult.login_template.headers, null, 2)}</pre>
                                            </div>
                                            <div>
                                                <strong>Body:</strong>
                                                <pre className="bg-white mt-1 p-2 rounded text-xs overflow-auto max-h-40 whitespace-pre-wrap">{probeResult.login_template.body}</pre>
                                            </div>
                                            {probeResult.login_template.fields && probeResult.login_template.fields.length > 0 && (
                                                <div>
                                                    <strong>字段解析:</strong>
                                                    <div className="bg-white mt-1 p-2 rounded text-xs overflow-auto max-h-40 space-y-1">
                                                        {probeResult.login_template.fields.map((f: any, idx: number) => (
                                                            <div key={idx} className="flex justify-between gap-2">
                                                                <span className="w-32 font-medium">{f.key}</span>
                                                                <span className="w-20 text-gray-600">{f.role}</span>
                                                                <span className="flex-1 break-all text-gray-700">{f.value}</span>
                                                            </div>
                                                        ))}
                                                    </div>
                                                </div>
                                            )}
                                            <div>
                                                <strong>字段映射:</strong>
                                                <pre className="bg-white mt-1 p-2 rounded text-xs overflow-auto max-h-32">{JSON.stringify(probeResult.login_template.field_mapping, null, 2)}</pre>
                                            </div>
                                            <p className="text-xs text-gray-500">提交任务时将作为 config.login_template 保存，可后续直接复用。</p>
                                        </div>
                                    </div>
                                )}
                            </div>

                            {/* Debug Info */}
                            <div className="border-t pt-2">
                                <details>
                                    <summary className="text-xs text-gray-400 cursor-pointer">调试信息 (Raw JSON)</summary>
                                    <pre className="bg-slate-50 p-2 rounded text-[10px] mt-1 overflow-auto max-h-40">
                                        {JSON.stringify(probeResult, null, 2)}
                                    </pre>
                                </details>
                            </div>
                        </CardContent>
                    </Card>
                )}

                {/* Step 3: Configuration */}
                {probeResult && (
                    <Card>
                        <CardHeader>
                            <CardTitle>步骤 3: 配置</CardTitle>
                        </CardHeader>
                        <CardContent className="space-y-4">
                            <div className="grid grid-cols-2 gap-4">
                                <div>
                                    <label className="text-sm font-medium">策略</label>
                                    <select
                                        className="flex h-10 w-full items-center justify-between rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background placeholder:text-muted-foreground focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                                        value={config.strategy}
                                        onChange={(e) => setConfig({ ...config, strategy: e.target.value })}
                                    >
                                        <option value="spray">喷射模式（一个密码，多个用户）</option>
                                        <option value="brute">暴力模式（一个用户，多个密码）</option>
                                    </select>
                                </div>
                                <div>
                                    <label className="text-sm font-medium">并发数</label>
                                    <Input
                                        type="number"
                                        value={config.concurrency}
                                        onChange={(e) => setConfig({ ...config, concurrency: parseInt(e.target.value) })}
                                    />
                                </div>
                            </div>
                            <Button onClick={handleSubmit} className="w-full">创建并启动任务</Button>
                        </CardContent>
                    </Card>
                )}
            </div>
        </div>
    )
}
