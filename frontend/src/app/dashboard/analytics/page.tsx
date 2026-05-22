'use client';

import React, { useEffect, useState } from 'react';
import DashboardLayout from '@/components/layout/DashboardLayout';
import { DocumentTextIcon, CheckCircleIcon, FolderIcon } from '@heroicons/react/24/outline';
import api from '@/services/api';

export default function AnalyticsPage() {
  const [stats, setStats] = useState({
    totalProjects: 0,
    totalGenerations: 0,
    completedGenerations: 0,
  });
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    loadAnalytics();
  }, []);

  const loadAnalytics = async () => {
    try {
      const projectsRes = await api.get('/projects');
      const projects = projectsRes.data || [];
      
      let totalGens = 0;
      let completedGens = 0;
      
      for (const project of projects) {
        const genRes = await api.get(`/generations/project/${project.id}`);
        const gens = genRes.data || [];
        totalGens += gens.length;
        completedGens += gens.filter((g: any) => g.status === 'completed').length;
      }
      
      setStats({
        totalProjects: projects.length,
        totalGenerations: totalGens,
        completedGenerations: completedGens,
      });
    } catch (error) {
      console.error('Failed to load analytics:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const analyticsData = [
    { name: 'Total Projects', value: stats.totalProjects, icon: FolderIcon, color: 'bg-primary-500' },
    { name: 'Total Generations', value: stats.totalGenerations, icon: DocumentTextIcon, color: 'bg-accent-500' },
    { name: 'Completed', value: stats.completedGenerations, icon: CheckCircleIcon, color: 'bg-success-500' },
    { name: 'Success Rate', value: stats.totalGenerations > 0 ? `${Math.round((stats.completedGenerations / stats.totalGenerations) * 100)}%` : '0%', icon: CheckCircleIcon, color: 'bg-warning-500' },
  ];

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Analytics</h2>
          <p className="mt-1 text-sm text-gray-500">Your usage statistics</p>
        </div>

        {isLoading ? (
          <div className="text-center py-12">
            <div className="w-12 h-12 border-4 border-primary-500 border-t-transparent rounded-full animate-spin mx-auto" />
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              {analyticsData.map((stat) => (
                <div key={stat.name} className="bg-white rounded-xl border border-gray-200 p-6">
                  <div className={`w-12 h-12 ${stat.color} rounded-lg flex items-center justify-center mb-4`}>
                    <stat.icon className="w-6 h-6 text-white" />
                  </div>
                  <p className="text-2xl font-bold text-gray-900">{stat.value}</p>
                  <p className="text-sm text-gray-500">{stat.name}</p>
                </div>
              ))}
            </div>

            {stats.totalProjects === 0 && (
              <div className="text-center py-12 bg-white rounded-xl border border-gray-200">
                <p className="text-gray-500">Create projects and generate documents to see analytics</p>
              </div>
            )}
          </>
        )}
      </div>
    </DashboardLayout>
  );
}