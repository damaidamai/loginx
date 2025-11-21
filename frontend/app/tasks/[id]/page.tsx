"use client"

import { useEffect, useState } from "react"
import { useParams } from "next/navigation"
import api from "@/lib/api"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Loader2 } from "lucide-react"

export default function TaskDetailsPage() {
    const params = useParams()
    const id = params.id
    const [task, setTask] = useState<any>(null)
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        if (id) fetchTask()
    }, [id])

    const fetchTask = async () => {
        try {
            const res = await api.get(`/api/tasks/${id}`)
            setTask(res.data)
        } catch (error) {
            console.error("Failed to fetch task", error)
        } finally {
            setLoading(false)
        }
    }

    if (loading) return <div className="flex justify-center py-10"><Loader2 className="animate-spin" /></div>
    if (!task) return <div className="text-center py-10">任务未找到</div>

    const probeResult = task.probe_result
    const analysisData = probeResult?.analysis_data ? JSON.parse(probeResult.analysis_data) : null
    const llmAnalysis = analysisData?.llm_analysis ?? analysisData
    const activeProbe = analysisData?.active_probe
    const consoleLogs = analysisData?.console_logs ?? []
    const networkLogs = analysisData?.network_logs ?? []
    const htmlSnapshot = analysisData?.html
    const loginTemplate = analysisData?.login_template ?? (config?.login_template || null)
    const detectedFields = probeResult?.detected_fields ? JSON.parse(probeResult.detected_fields) : []
    const config = task.config ? JSON.parse(task.config) : {}

    return (
        <div className="container mx-auto py-10 space-y-6">
            <div className="flex justify-between items-center">
                <h1 className="text-3xl font-bold">任务详情 #{task.id}</h1>
                <Badge variant={task.status === 'completed' ? 'default' : 'secondary'}>
                    {task.status}
                </Badge>
            </div>

            {/* Task Info */}
            <Card>
                <CardHeader>
                    <CardTitle>基本信息</CardTitle>
                </CardHeader>
                <CardContent className="grid grid-cols-2 gap-4">
                    <div>
                        <label className="text-sm font-medium text-gray-500">目标 URL</label>
                        <p className="font-mono text-sm break-all">{task.url}</p>
                    </div>
                    <div>
                        <label className="text-sm font-medium text-gray-500">创建时间</label>
                        <p>{new Date(task.created_at).toLocaleString()}</p>
                    </div>
                    <div>
                        <label className="text-sm font-medium text-gray-500">策略</label>
                        <p>{config.strategy === 'spray' ? '喷射模式' : '暴力模式'}</p>
                    </div>
                    <div>
                        <label className="text-sm font-medium text-gray-500">并发数</label>
                        <p>{config.concurrency}</p>
                    </div>
                </CardContent>
            </Card>

            {/* Probe Result */}
            {probeResult && (
                <Card>
                    <CardHeader>
                        <CardTitle>探测结果</CardTitle>
                    </CardHeader>
                    <CardContent>
                        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                            <div>
                                <h3 className="font-semibold mb-2">页面截图</h3>
                                {probeResult.screenshot_path && (
                                    <img src={probeResult.screenshot_path} alt="Screenshot" className="border rounded shadow-sm max-w-full" />
                                )}
                            </div>
                            <div>
                                <h3 className="font-semibold mb-2">分析概览</h3>
                                <p className="mb-2"><strong>可行性:</strong> {probeResult.feasibility_level}</p>

                                {activeProbe && activeProbe.logs && (
                                    <div className="mt-4 space-y-1 text-sm">
                                        <strong>主动探测详情:</strong>
                                        <div className="grid grid-cols-2 gap-2 bg-slate-50 p-2 rounded">
                                            <div>
                                                <span className="text-gray-500">加密提交:</span>
                                                <span className={activeProbe.encryption_detected ? "ml-2 text-amber-600 font-medium" : "ml-2 text-green-600"}>
                                                    {activeProbe.encryption_detected ? "是 (需处理)" : "否 (明文)"}
                                                </span>
                                            </div>
                                            <div>
                                                <span className="text-gray-500">速率限制:</span>
                                                <span className={activeProbe.rate_limit_detected ? "ml-2 text-red-600 font-medium" : "ml-2 text-green-600"}>
                                                    {activeProbe.rate_limit_detected ? "检测到" : "未检测到"}
                                                </span>
                                            </div>
                                            <div>
                                                <span className="text-gray-500">验证码:</span>
                                                <span className={activeProbe.captcha_detected ? "ml-2 text-amber-600 font-medium" : "ml-2 text-gray-600"}>
                                                    {activeProbe.captcha_detected ? "检测到" : "未检测到"}
                                                </span>
                                            </div>
                                            <div>
                                                <span className="text-gray-500">验证码绕过:</span>
                                                <span className="ml-2 text-gray-600">
                                                    {activeProbe.captcha_detected
                                                        ? (activeProbe.captcha_bypass_success ? "成功" : "失败/未知")
                                                        : "N/A"}
                                                </span>
                                            </div>
                                        </div>
                                        <div className="mt-1">
                                            <span className="text-gray-500">探测日志:</span>
                                            <pre className="bg-slate-100 p-2 rounded text-xs mt-1 overflow-auto max-h-20">
                                                {activeProbe.logs.join("\n")}
                                            </pre>
                                        </div>
                                    </div>
                                )}

                                {llmAnalysis && (
                                    <div className="mt-4">
                                        <strong>AI 深度分析:</strong>
                                        <pre className="bg-slate-100 p-2 rounded text-xs mt-1 overflow-auto max-h-60 whitespace-pre-wrap">
                                            {llmAnalysis.analysis ?? JSON.stringify(llmAnalysis, null, 2)}
                                        </pre>
                                    </div>
                                )}
                                </div>
                            </div>

                        <div className="mt-6 space-y-4">
                            <h3 className="font-semibold mb-2">检测到的字段 & 填充策略</h3>
                            <div className="bg-slate-50 p-4 rounded border">
                                {detectedFields.length > 0 || (config.field_fillings && config.field_fillings.length > 0) ? (
                                    <ul className="space-y-2">
                                        {(config.field_fillings || detectedFields).map((field: any, index: number) => (
                                            <li key={index} className="text-sm">
                                                <span className="font-medium capitalize">{field.role}:</span>{" "}
                                                <code className="bg-slate-200 px-1 rounded">{field.selector}</code>{" "}
                                                {field.fill_mode && (
                                                    <span className="text-gray-600 ml-2">→ {field.fill_mode}{field.fixed_value ? ` (${field.fixed_value})` : ""}</span>
                                                )}
                                            </li>
                                        ))}
                                    </ul>
                                ) : (
                                    <p className="text-sm text-gray-500">未检测到字段</p>
                                )}
                            </div>

                            {consoleLogs.length > 0 && (
                                <div>
                                    <h3 className="font-semibold mb-2">Console 日志</h3>
                                    <pre className="bg-slate-50 p-3 rounded border text-xs overflow-auto max-h-48">
                                        {consoleLogs.map((log: any) => `[${log.type}] ${log.text}`).join("\n")}
                                    </pre>
                                </div>
                            )}

                            {networkLogs.length > 0 && (
                                <div>
                                    <h3 className="font-semibold mb-2">网络请求 (前 10 条)</h3>
                                    <div className="bg-slate-50 p-3 rounded border text-xs space-y-2 max-h-80 overflow-auto">
                                        {networkLogs.slice(0, 10).map((log: any, idx: number) => (
                                            <div key={idx} className="break-all">
                                                <div className="font-medium">{log.status} {log.resource_type}</div>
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

                            {htmlSnapshot && (
                                <div>
                                    <h3 className="font-semibold mb-2">HTML 快照 (截断)</h3>
                                    <pre className="bg-slate-50 p-3 rounded border text-xs overflow-auto max-h-64 whitespace-pre-wrap">
                                        {htmlSnapshot.slice(0, 2000)}
                                        {htmlSnapshot.length > 2000 ? "\n...[truncated]" : ""}
                                    </pre>
                                </div>
                            )}

                            {loginTemplate && (
                                <div>
                                    <h3 className="font-semibold mb-2">登录请求模版</h3>
                                    <div className="bg-slate-50 p-3 rounded border space-y-2 text-sm">
                                        <div><strong>URL:</strong> {loginTemplate.url}</div>
                                        <div><strong>Method:</strong> {loginTemplate.method}</div>
                                        <div>
                                            <strong>Headers:</strong>
                                            <pre className="bg-white mt-1 p-2 rounded text-xs overflow-auto max-h-40">{JSON.stringify(loginTemplate.headers, null, 2)}</pre>
                                        </div>
                                        <div>
                                            <strong>Body:</strong>
                                            <pre className="bg-white mt-1 p-2 rounded text-xs overflow-auto max-h-40 whitespace-pre-wrap">{loginTemplate.body}</pre>
                                        </div>
                                        {loginTemplate.fields && loginTemplate.fields.length > 0 && (
                                            <div>
                                                <strong>字段解析:</strong>
                                                <div className="bg-white mt-1 p-2 rounded text-xs overflow-auto max-h-40 space-y-1">
                                                    {loginTemplate.fields.map((f: any, idx: number) => (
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
                                            <pre className="bg-white mt-1 p-2 rounded text-xs overflow-auto max-h-32">{JSON.stringify(loginTemplate.field_mapping, null, 2)}</pre>
                                        </div>
                                    </div>
                                </div>
                            )}
                        </div>
                    </CardContent>
                </Card>
            )}
        </div>
    )
}
