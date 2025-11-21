"use client"

import { useEffect, useState } from "react"
import Link from "next/link"
import api from "@/lib/api"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Plus } from "lucide-react"

export default function TasksPage() {
    const [tasks, setTasks] = useState<any[]>([])
    const [loading, setLoading] = useState(true)

    useEffect(() => {
        fetchTasks()
    }, [])

    const fetchTasks = async () => {
        try {
            const res = await api.get("/api/tasks/")
            setTasks(res.data)
        } catch (error) {
            console.error("Failed to fetch tasks", error)
        } finally {
            setLoading(false)
        }
    }

    return (
        <div className="container mx-auto py-10">
            <div className="flex justify-between items-center mb-8">
                <h1 className="text-3xl font-bold">任务列表</h1>
                <Link href="/tasks/new">
                    <Button>
                        <Plus className="mr-2 h-4 w-4" />
                        新建任务
                    </Button>
                </Link>
            </div>

            <Card>
                <CardHeader>
                    <CardTitle>所有任务</CardTitle>
                </CardHeader>
                <CardContent>
                    {loading ? (
                        <div className="text-center py-4">加载中...</div>
                    ) : tasks.length === 0 ? (
                        <div className="text-center py-10 text-gray-500">
                            暂无任务，请点击右上角创建新任务。
                        </div>
                    ) : (
                        <div className="relative w-full overflow-auto">
                            <table className="w-full caption-bottom text-sm">
                                <thead className="[&_tr]:border-b">
                                    <tr className="border-b transition-colors hover:bg-muted/50 data-[state=selected]:bg-muted">
                                        <th className="h-12 px-4 text-left align-middle font-medium text-muted-foreground">ID</th>
                                        <th className="h-12 px-4 text-left align-middle font-medium text-muted-foreground">URL</th>
                                        <th className="h-12 px-4 text-left align-middle font-medium text-muted-foreground">状态</th>
                                        <th className="h-12 px-4 text-left align-middle font-medium text-muted-foreground">创建时间</th>
                                        <th className="h-12 px-4 text-left align-middle font-medium text-muted-foreground">操作</th>
                                    </tr>
                                </thead>
                                <tbody className="[&_tr:last-child]:border-0">
                                    {tasks.map((task) => (
                                        <tr key={task.id} className="border-b transition-colors hover:bg-muted/50 data-[state=selected]:bg-muted">
                                            <td className="p-4 align-middle">{task.id}</td>
                                            <td className="p-4 align-middle max-w-xs truncate" title={task.url}>{task.url}</td>
                                            <td className="p-4 align-middle">
                                                <span className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ${task.status === 'completed' ? 'bg-green-100 text-green-800' :
                                                        task.status === 'failed' ? 'bg-red-100 text-red-800' :
                                                            task.status === 'running' ? 'bg-blue-100 text-blue-800' :
                                                                'bg-gray-100 text-gray-800'
                                                    }`}>
                                                    {task.status}
                                                </span>
                                            </td>
                                            <td className="p-4 align-middle">{new Date(task.created_at).toLocaleString()}</td>
                                            <td className="p-4 align-middle">
                                                <Link href={`/tasks/${task.id}`}>
                                                    <Button variant="outline" size="sm">查看详情</Button>
                                                </Link>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}
                </CardContent>
            </Card>
        </div>
    )
}
