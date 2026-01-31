"""
Database migration for LangGraph and LangSmith integration
Run this to add necessary columns for visualization and tracing
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

# revision identifiers
revision = 'langgraph_langsmith_001'
down_revision = None  # Set to your current revision
branch_labels = None
depends_on = None


def upgrade():
    """Add columns for LangGraph visualization and LangSmith tracing"""
    
    # Enhance trace_logs table
    op.add_column('trace_logs', 
        sa.Column('langsmith_run_id', UUID(as_uuid=True), nullable=True)
    )
    op.add_column('trace_logs', 
        sa.Column('langgraph_node_id', sa.String(100), nullable=True)
    )
    op.add_column('trace_logs', 
        sa.Column('parent_run_id', UUID(as_uuid=True), nullable=True)
    )
    op.add_column('trace_logs', 
        sa.Column('run_tree_path', sa.String(500), nullable=True)
    )
    op.add_column('trace_logs', 
        sa.Column('node_type', sa.String(50), nullable=True)
    )
    op.add_column('trace_logs', 
        sa.Column('routing_decision', sa.String(100), nullable=True)
    )
    
    # Add indexes for performance
    op.create_index('idx_trace_logs_langsmith_run', 'trace_logs', ['langsmith_run_id'])
    op.create_index('idx_trace_logs_parent_run', 'trace_logs', ['parent_run_id'])
    op.create_index('idx_trace_logs_node_id', 'trace_logs', ['langgraph_node_id'])
    
    # Enhance queries table
    op.add_column('queries', 
        sa.Column('langsmith_run_id', UUID(as_uuid=True), nullable=True)
    )
    op.add_column('queries', 
        sa.Column('langgraph_visualization_data', sa.JSON, nullable=True)
    )
    op.add_column('queries', 
        sa.Column('workflow_type', sa.String(50), nullable=True)
    )
    op.add_column('queries', 
        sa.Column('retry_count', sa.Integer, default=0)
    )
    
    # Add index
    op.create_index('idx_queries_langsmith_run', 'queries', ['langsmith_run_id'])
    
    # Create new table for graph visualization metadata
    op.create_table(
        'graph_executions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('query_id', UUID(as_uuid=True), sa.ForeignKey('queries.id', ondelete='CASCADE'), nullable=False),
        sa.Column('graph_structure', sa.JSON, nullable=False),
        sa.Column('execution_path', sa.JSON, nullable=False),
        sa.Column('routing_decisions', sa.JSON, default={}),
        sa.Column('node_timings', sa.JSON, default={}),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Index('idx_graph_executions_query', 'query_id')
    )
    
    print("✅ Migration complete: LangGraph and LangSmith columns added")


def downgrade():
    """Remove LangGraph and LangSmith enhancements"""
    
    # Drop table
    op.drop_table('graph_executions')
    
    # Drop indexes from queries
    op.drop_index('idx_queries_langsmith_run', table_name='queries')
    
    # Drop columns from queries
    op.drop_column('queries', 'retry_count')
    op.drop_column('queries', 'workflow_type')
    op.drop_column('queries', 'langgraph_visualization_data')
    op.drop_column('queries', 'langsmith_run_id')
    
    # Drop indexes from trace_logs
    op.drop_index('idx_trace_logs_node_id', table_name='trace_logs')
    op.drop_index('idx_trace_logs_parent_run', table_name='trace_logs')
    op.drop_index('idx_trace_logs_langsmith_run', table_name='trace_logs')
    
    # Drop columns from trace_logs
    op.drop_column('trace_logs', 'routing_decision')
    op.drop_column('trace_logs', 'node_type')
    op.drop_column('trace_logs', 'run_tree_path')
    op.drop_column('trace_logs', 'parent_run_id')
    op.drop_column('trace_logs', 'langgraph_node_id')
    op.drop_column('trace_logs', 'langsmith_run_id')
    
    print("✅ Downgrade complete: LangGraph and LangSmith columns removed")
