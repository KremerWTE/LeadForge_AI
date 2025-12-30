'use client';

import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import Link from 'next/link';
import { communicationApi, Task } from '@/lib/api';
import clsx from 'clsx';

function PriorityBadge({ priority }: { priority: string }) {
  const colors: Record<string, string> = {
    low: 'bg-gray-100 text-gray-600',
    medium: 'bg-blue-100 text-blue-700',
    high: 'bg-orange-100 text-orange-700',
    urgent: 'bg-red-100 text-red-700',
  };

  return (
    <span className={clsx('px-2 py-0.5 rounded text-xs font-medium', colors[priority])}>
      {priority}
    </span>
  );
}

function TaskTypeIcon({ type }: { type: string }) {
  const icons: Record<string, string> = {
    follow_up: '↩️',
    call: '📞',
    email: '✉️',
    meeting: '📅',
    research: '🔍',
    other: '📋',
  };

  return <span className="mr-2">{icons[type] || '📋'}</span>;
}

function TaskRow({ task, onComplete, onSkip }: { task: Task; onComplete: () => void; onSkip: () => void }) {
  const isOverdue = new Date(task.due_date) < new Date() && task.status === 'pending';

  return (
    <div
      className={clsx(
        'flex items-center justify-between p-4 border-b hover:bg-slate-50',
        isOverdue && 'bg-red-50'
      )}
    >
      <div className="flex items-center gap-4 flex-1">
        <input
          type="checkbox"
          checked={task.status === 'completed'}
          onChange={onComplete}
          className="h-5 w-5 rounded border-gray-300"
          disabled={task.status === 'completed'}
        />

        <div className="flex-1">
          <div className="flex items-center gap-2">
            <TaskTypeIcon type={task.task_type} />
            <span
              className={clsx(
                'font-medium',
                task.status === 'completed' && 'line-through text-slate-400'
              )}
            >
              {task.title}
            </span>
            <PriorityBadge priority={task.priority} />
          </div>

          {task.lead_company_name && (
            <Link
              href={`/leads/${task.lead_id}`}
              className="text-sm text-primary-600 hover:underline mt-1 block"
            >
              {task.lead_company_name}
            </Link>
          )}

          {task.description && (
            <p className="text-sm text-slate-500 mt-1">{task.description}</p>
          )}
        </div>
      </div>

      <div className="flex items-center gap-4">
        <span
          className={clsx(
            'text-sm',
            isOverdue ? 'text-red-600 font-medium' : 'text-slate-500'
          )}
        >
          {isOverdue && 'Overdue: '}
          {new Date(task.due_date).toLocaleDateString()}
        </span>

        {task.status === 'pending' && (
          <button
            onClick={onSkip}
            className="text-sm text-slate-500 hover:text-slate-700"
          >
            Skip
          </button>
        )}
      </div>
    </div>
  );
}

export default function TasksPage() {
  const queryClient = useQueryClient();
  const [filter, setFilter] = useState<'all' | 'today' | 'overdue' | 'completed'>('all');
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newTask, setNewTask] = useState({
    title: '',
    task_type: 'follow_up',
    due_date: new Date().toISOString().split('T')[0],
    priority: 'medium',
    description: '',
  });

  const { data: allTasks, isLoading: allLoading } = useQuery({
    queryKey: ['tasks', 'all'],
    queryFn: () => communicationApi.listTasks({ status: filter === 'completed' ? 'completed' : 'pending' }),
    enabled: filter === 'all' || filter === 'completed',
  });

  const { data: todayTasks, isLoading: todayLoading } = useQuery({
    queryKey: ['tasks', 'today'],
    queryFn: () => communicationApi.getTasksDueToday(),
    enabled: filter === 'today',
  });

  const { data: overdueTasks, isLoading: overdueLoading } = useQuery({
    queryKey: ['tasks', 'overdue'],
    queryFn: () => communicationApi.getOverdueTasks(),
    enabled: filter === 'overdue',
  });

  const completeMutation = useMutation({
    mutationFn: (taskId: string) => communicationApi.completeTask(taskId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
    },
  });

  const skipMutation = useMutation({
    mutationFn: (taskId: string) => communicationApi.updateTask(taskId, { status: 'skipped' }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
    },
  });

  const createMutation = useMutation({
    mutationFn: communicationApi.createTask,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['tasks'] });
      setShowCreateForm(false);
      setNewTask({
        title: '',
        task_type: 'follow_up',
        due_date: new Date().toISOString().split('T')[0],
        priority: 'medium',
        description: '',
      });
    },
  });

  const tasks = filter === 'today' ? todayTasks : filter === 'overdue' ? overdueTasks : allTasks;
  const isLoading = filter === 'today' ? todayLoading : filter === 'overdue' ? overdueLoading : allLoading;

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    createMutation.mutate(newTask);
  };

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Tasks</h1>
          <p className="text-slate-600">Manage your follow-ups and reminders</p>
        </div>
        <button
          onClick={() => setShowCreateForm(!showCreateForm)}
          className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700"
        >
          {showCreateForm ? 'Cancel' : 'New Task'}
        </button>
      </div>

      {/* Create Task Form */}
      {showCreateForm && (
        <div className="bg-white rounded-lg shadow p-6 mb-6">
          <h2 className="text-lg font-semibold mb-4">Create Task</h2>
          <form onSubmit={handleCreate} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Title *</label>
              <input
                type="text"
                value={newTask.title}
                onChange={(e) => setNewTask({ ...newTask, title: e.target.value })}
                className="w-full border rounded-lg px-3 py-2"
                placeholder="e.g., Follow up with John at Acme Corp"
                required
              />
            </div>

            <div className="grid grid-cols-3 gap-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Type</label>
                <select
                  value={newTask.task_type}
                  onChange={(e) => setNewTask({ ...newTask, task_type: e.target.value })}
                  className="w-full border rounded-lg px-3 py-2"
                >
                  <option value="follow_up">Follow Up</option>
                  <option value="call">Call</option>
                  <option value="email">Email</option>
                  <option value="meeting">Meeting</option>
                  <option value="research">Research</option>
                  <option value="other">Other</option>
                </select>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Due Date</label>
                <input
                  type="date"
                  value={newTask.due_date}
                  onChange={(e) => setNewTask({ ...newTask, due_date: e.target.value })}
                  className="w-full border rounded-lg px-3 py-2"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Priority</label>
                <select
                  value={newTask.priority}
                  onChange={(e) => setNewTask({ ...newTask, priority: e.target.value })}
                  className="w-full border rounded-lg px-3 py-2"
                >
                  <option value="low">Low</option>
                  <option value="medium">Medium</option>
                  <option value="high">High</option>
                  <option value="urgent">Urgent</option>
                </select>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">Description</label>
              <textarea
                value={newTask.description}
                onChange={(e) => setNewTask({ ...newTask, description: e.target.value })}
                className="w-full border rounded-lg px-3 py-2"
                rows={2}
                placeholder="Optional notes..."
              />
            </div>

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={createMutation.isPending || !newTask.title}
                className="px-4 py-2 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50"
              >
                {createMutation.isPending ? 'Creating...' : 'Create Task'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Filter Tabs */}
      <div className="flex gap-2 mb-6">
        {(['all', 'today', 'overdue', 'completed'] as const).map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={clsx(
              'px-4 py-2 rounded-lg text-sm font-medium transition',
              filter === f
                ? 'bg-primary-600 text-white'
                : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
            )}
          >
            {f === 'all' && 'All Pending'}
            {f === 'today' && 'Due Today'}
            {f === 'overdue' && 'Overdue'}
            {f === 'completed' && 'Completed'}
          </button>
        ))}
      </div>

      {/* Task List */}
      {isLoading ? (
        <div className="text-center py-8">Loading tasks...</div>
      ) : tasks && tasks.length > 0 ? (
        <div className="bg-white rounded-lg shadow overflow-hidden">
          {tasks.map((task: Task) => (
            <TaskRow
              key={task.id}
              task={task}
              onComplete={() => completeMutation.mutate(task.id)}
              onSkip={() => skipMutation.mutate(task.id)}
            />
          ))}
        </div>
      ) : (
        <div className="bg-white rounded-lg shadow p-8 text-center">
          <div className="text-4xl mb-4">
            {filter === 'today' && '🎉'}
            {filter === 'overdue' && '✨'}
            {filter === 'all' && '📋'}
            {filter === 'completed' && '📝'}
          </div>
          <h3 className="text-lg font-medium text-slate-900 mb-2">
            {filter === 'today' && 'Nothing due today!'}
            {filter === 'overdue' && 'No overdue tasks!'}
            {filter === 'all' && 'No pending tasks'}
            {filter === 'completed' && 'No completed tasks yet'}
          </h3>
          <p className="text-slate-600">
            {filter === 'today' && 'Enjoy your day or check overdue tasks.'}
            {filter === 'overdue' && "You're all caught up."}
            {filter === 'all' && 'Create a task to get started.'}
            {filter === 'completed' && 'Complete some tasks to see them here.'}
          </p>
        </div>
      )}
    </div>
  );
}
