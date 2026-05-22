'use client';

import React, { useEffect, useState } from 'react';
import Link from 'next/link';
import DashboardLayout from '@/components/layout/DashboardLayout';
import {
  FolderIcon,
  DocumentTextIcon,
  Square3Stack3DIcon,
  PlusIcon,
} from '@heroicons/react/24/outline';
import { useAuthStore } from '@/store/authStore';
import api from '@/services/api';

export default function DashboardPage() {
  const { user } = useAuthStore();
  const [projects, setProjects] = useState<any[]>([]);
  const [generations, setGenerations] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    try {
      const [projectsRes, templatesRes] = await Promise.allSettled([
        api.get('/projects'),
        api.get('/templates/system'),
      ]);
      
      if (projectsRes.status === 'fulfilled') {
        setProjects(projectsRes.value.data || []);
      }
      if (templatesRes.status === 'fulfilled') {
        // templates loaded
      }
    } catch (error) {
      console.error('Failed to load dashboard data:', error);
    } finally {
      setIsLoading(false);
    }
  };
  
  const stats = [
    { name: 'Total Projects', value: projects.length, icon: FolderIcon, color: 'bg-primary-500' },
    { name: 'Documents Generated', value: generations.length, icon: DocumentTextIcon, color: 'bg-accent-500' },
    { name: 'Templates Available', value: '5', icon: Square3Stack3DIcon, color: 'bg-success-500' },
    { name: 'Plan', value: (user?.tier || 'free').toUpperCase(), icon: Square3Stack3DIcon, color: 'bg-warning-500' },
  ];

  return (
    <DashboardLayout>
      <div className="space-y-6">
        {/* Welcome Section */}
        <div className="bg-gradient-to-r from-primary-600 to-accent-600 rounded-2xl p-8 text-white">
          <h2 className="text-2xl font-bold">
            Welcome, {user?.full_name?.split(' ')[0] || user?.email?.split('@')[0] || 'User'}! 👋
          </h2>
          <p className="mt-2 text-primary-100">
            Ready to create your next masterpiece? Start a new project to begin generating LaTeX documents.
          </p>
          <div className="mt-6 flex items-center space-x-4">
            <Link href="/dashboard/projects/new" className="inline-flex items-center px-4 py-2 bg-white text-primary-600 rounded-lg font-medium text-sm hover:bg-primary-50 transition-colors">
              <PlusIcon className="w-5 h-5 mr-2" />New Project
            </Link>
            <Link href="/dashboard/projects" className="inline-flex items-center px-4 py-2 bg-primary-500 text-white rounded-lg font-medium text-sm border border-primary-400 hover:bg-primary-400 transition-colors">
              View Projects
            </Link>
          </div>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {stats.map((stat) => (
            <div key={stat.name} className="bg-white rounded-xl border border-gray-200 p-6 hover:shadow-md transition-shadow">
              <div className="flex items-center justify-between">
                <div className={`w-12 h-12 ${stat.color} rounded-lg flex items-center justify-center`}>
                  <stat.icon className="w-6 h-6 text-white" />
                </div>
              </div>
              <p className="mt-4 text-2xl font-bold text-gray-900">{stat.value}</p>
              <p className="mt-1 text-sm text-gray-500">{stat.name}</p>
            </div>
          ))}
        </div>

        {/* Empty State or Project List */}
        {isLoading ? (
          <div className="bg-white rounded-xl border border-gray-200 p-12 text-center">
            <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto" />
            <p className="mt-4 text-sm text-gray-500">Loading your projects...</p>
          </div>
        ) : projects.length === 0 ? (
          <div className="bg-white rounded-xl border border-gray-200 p-12 text-center">
            <FolderIcon className="w-16 h-16 text-gray-300 mx-auto" />
            <h3 className="mt-4 text-lg font-semibold text-gray-900">No projects yet</h3>
            <p className="mt-2 text-sm text-gray-500">Create your first project to start generating LaTeX documents</p>
            <Link href="/dashboard/projects/new" className="mt-4 inline-flex items-center px-4 py-2 bg-primary-600 text-white rounded-lg text-sm font-medium hover:bg-primary-700 transition-colors">
              <PlusIcon className="w-5 h-5 mr-2" />Create First Project
            </Link>
          </div>
        ) : (
          <div className="bg-white rounded-xl border border-gray-200">
            <div className="px-6 py-4 border-b border-gray-200 flex items-center justify-between">
              <h3 className="text-lg font-semibold text-gray-900">Your Projects</h3>
              <Link href="/dashboard/projects" className="text-sm font-medium text-primary-600 hover:text-primary-700">View all →</Link>
            </div>
            <div className="divide-y divide-gray-100">
              {projects.slice(0, 5).map((project) => (
                <Link key={project.id} href={`/dashboard/projects/${project.id}`} className="px-6 py-4 flex items-center justify-between hover:bg-gray-50 transition-colors">
                  <div className="flex items-center space-x-3">
                    <FolderIcon className="w-5 h-5 text-primary-500" />
                    <div>
                      <p className="text-sm font-medium text-gray-900">{project.name}</p>
                      <p className="text-xs text-gray-500">{project.description || 'No description'}</p>
                    </div>
                  </div>
                  <span className="text-xs text-gray-400">Active</span>
                </Link>
              ))}
            </div>
          </div>
        )}

        {/* Quick Actions */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <Link href="/dashboard/projects/new" className="bg-white rounded-xl border border-gray-200 p-6 hover:shadow-md hover:border-primary-200 transition-all group">
            <div className="w-12 h-12 bg-primary-50 rounded-lg flex items-center justify-center group-hover:bg-primary-100 transition-colors">
              <PlusIcon className="w-6 h-6 text-primary-600" />
            </div>
            <h4 className="mt-4 text-lg font-semibold text-gray-900">New Project</h4>
            <p className="mt-1 text-sm text-gray-500">Start a new LaTeX project</p>
          </Link>
          <Link href="/dashboard/templates" className="bg-white rounded-xl border border-gray-200 p-6 hover:shadow-md hover:border-accent-200 transition-all group">
            <div className="w-12 h-12 bg-accent-50 rounded-lg flex items-center justify-center group-hover:bg-accent-100 transition-colors">
              <Square3Stack3DIcon className="w-6 h-6 text-accent-600" />
            </div>
            <h4 className="mt-4 text-lg font-semibold text-gray-900">Browse Templates</h4>
            <p className="mt-1 text-sm text-gray-500">Choose from 5+ templates</p>
          </Link>
          <Link href="/dashboard/settings" className="bg-white rounded-xl border border-gray-200 p-6 hover:shadow-md hover:border-success-200 transition-all group">
            <div className="w-12 h-12 bg-success-50 rounded-lg flex items-center justify-center group-hover:bg-success-100 transition-colors">
              <DocumentTextIcon className="w-6 h-6 text-success-600" />
            </div>
            <h4 className="mt-4 text-lg font-semibold text-gray-900">Settings</h4>
            <p className="mt-1 text-sm text-gray-500">Manage your account</p>
          </Link>
        </div>
      </div>
    </DashboardLayout>
  );
}