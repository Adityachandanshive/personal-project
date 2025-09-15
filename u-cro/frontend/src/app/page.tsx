import { DashboardLayout } from '@/components/layout/DashboardLayout';
import { DashboardOverview } from '@/components/dashboard/DashboardOverview';
import { CostAnalysisChart } from '@/components/charts/CostAnalysisChart';
import { ResourceUtilizationChart } from '@/components/charts/ResourceUtilizationChart';
import { SavingsChart } from '@/components/charts/SavingsChart';
import { ApplicationsTable } from '@/components/tables/ApplicationsTable';
import { RecommendationsCard } from '@/components/cards/RecommendationsCard';

export default function Dashboard() {
  return (
    <DashboardLayout>
      <div className="space-y-6">
        {/* Overview Metrics */}
        <DashboardOverview />

        {/* Charts Row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-6">
          <CostAnalysisChart className="lg:col-span-2" />
          <ResourceUtilizationChart />
        </div>

        {/* Savings and Recommendations */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <SavingsChart />
          <RecommendationsCard />
        </div>

        {/* Applications Table */}
        <ApplicationsTable />
      </div>
    </DashboardLayout>
  );
}
