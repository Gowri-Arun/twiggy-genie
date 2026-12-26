"""commerce foundation
Revision ID: 0001_commerce
"""
from alembic import op
import sqlalchemy as sa
revision = '0001_commerce'; down_revision = None; branch_labels = None; depends_on = None
def upgrade():
    op.create_table('restaurants', sa.Column('id', sa.String(8), primary_key=True), sa.Column('name', sa.String(120), nullable=False), sa.Column('city', sa.String(40), nullable=False), sa.Column('cuisine', sa.String(60), nullable=False), sa.Column('description', sa.Text(), nullable=False), sa.Column('lat', sa.Float(), nullable=False), sa.Column('lng', sa.Float(), nullable=False), sa.Column('rating', sa.Float(), nullable=False), sa.Column('open_hours', sa.String(20), nullable=False), sa.Column('is_open', sa.Boolean(), nullable=False), sa.Column('price_band', sa.Integer(), nullable=False))
    op.create_index('ix_restaurants_city', 'restaurants', ['city'])
    op.create_index('ix_restaurants_is_open', 'restaurants', ['is_open'])
    op.create_table('dishes', sa.Column('id', sa.String(8), primary_key=True), sa.Column('restaurant_id', sa.String(8), sa.ForeignKey('restaurants.id'), nullable=False), sa.Column('name', sa.String(120), nullable=False), sa.Column('veg_type', sa.String(10), nullable=False), sa.Column('jain_friendly', sa.Boolean(), nullable=False), sa.Column('spice_level', sa.Integer(), nullable=False), sa.Column('allergens', sa.JSON(), nullable=False), sa.Column('price', sa.Integer(), nullable=False), sa.Column('prep_minutes', sa.Integer(), nullable=False), sa.Column('rating', sa.Float(), nullable=False))
    op.create_index('ix_dishes_restaurant_id', 'dishes', ['restaurant_id'])
    op.create_table('users', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('email', sa.String(254), nullable=False, unique=True), sa.Column('password_hash', sa.String(255), nullable=False), sa.Column('created_at', sa.DateTime(), nullable=False))
    op.create_index('ix_users_email', 'users', ['email'])
    op.create_table('profiles', sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), primary_key=True), sa.Column('diet', sa.String(20), nullable=False), sa.Column('allergens', sa.JSON(), nullable=False), sa.Column('city', sa.String(40), nullable=False), sa.Column('budget', sa.Integer(), nullable=False), sa.Column('version', sa.Integer(), nullable=False))
    op.create_table('session_tokens', sa.Column('token_hash', sa.String(64), primary_key=True), sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False), sa.Column('expires_at', sa.DateTime(), nullable=False))
    op.create_index('ix_session_tokens_user_id', 'session_tokens', ['user_id'])
    op.create_index('ix_session_tokens_expires_at', 'session_tokens', ['expires_at'])
    op.create_table('carts', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False, unique=True), sa.Column('restaurant_id', sa.String(8), sa.ForeignKey('restaurants.id')), sa.Column('version', sa.Integer(), nullable=False))
    op.create_table('cart_items', sa.Column('id', sa.Integer(), primary_key=True), sa.Column('cart_id', sa.Integer(), sa.ForeignKey('carts.id'), nullable=False), sa.Column('dish_id', sa.String(8), sa.ForeignKey('dishes.id'), nullable=False), sa.Column('quantity', sa.Integer(), nullable=False), sa.UniqueConstraint('cart_id', 'dish_id'))
    op.create_index('ix_cart_items_cart_id', 'cart_items', ['cart_id'])
    op.create_table('orders', sa.Column('id', sa.String(36), primary_key=True), sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False), sa.Column('created_at', sa.DateTime(), nullable=False), sa.Column('cancelled_at', sa.DateTime()), sa.Column('snapshot', sa.JSON(), nullable=False), sa.Column('total', sa.Integer(), nullable=False), sa.Column('status', sa.String(30), nullable=False))
    op.create_index('ix_orders_user_id', 'orders', ['user_id'])
    op.create_table('confirmations', sa.Column('id', sa.String(48), primary_key=True), sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=False), sa.Column('cart_version', sa.Integer(), nullable=False), sa.Column('profile_version', sa.Integer(), nullable=False), sa.Column('total', sa.Integer(), nullable=False), sa.Column('snapshot', sa.JSON(), nullable=False), sa.Column('expires_at', sa.DateTime(), nullable=False), sa.Column('used_at', sa.DateTime()))
    op.create_index('ix_confirmations_user_id', 'confirmations', ['user_id'])
    op.create_index('ix_confirmations_expires_at', 'confirmations', ['expires_at'])
def downgrade():
    op.drop_table('confirmations'); op.drop_table('orders'); op.drop_table('cart_items'); op.drop_table('carts'); op.drop_table('session_tokens'); op.drop_table('profiles'); op.drop_table('users'); op.drop_table('dishes'); op.drop_table('restaurants')
