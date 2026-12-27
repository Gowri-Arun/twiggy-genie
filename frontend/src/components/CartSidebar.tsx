import { HERO_FOOD_IMAGE, handleImageError } from "../assets/foodImages";
import type { Cart, Dish } from "../types";

interface CartSidebarProps {
  cart: Cart | null;
  order: Record<string, unknown> | null;
  busy: boolean;
  onReviewOrder: () => void;
  onCancelOrder: () => void;
}

const rupees = (value?: unknown) =>
  `Rs ${Number(value || 0).toLocaleString("en-IN")}`;

export function CartSidebar({
  cart,
  order,
  busy,
  onReviewOrder,
  onCancelOrder,
}: CartSidebarProps) {
  const itemCount = cart?.items?.length || 0;

  return (
    <aside className="cart-sidebar">
      <section className="cart-card">
        <div className="cart-header">
          <div>
            <span className="cart-eyebrow">Your Cart</span>
            <h2>{itemCount > 0 ? `${itemCount} item${itemCount > 1 ? "s" : ""}` : "Empty cart"}</h2>
          </div>
          {cart?.eta_minutes && (
            <span className="cart-eta-pill">{cart.eta_minutes} min</span>
          )}
        </div>

        {itemCount === 0 ? (
          <div className="cart-empty">
            <svg width="56" height="56" viewBox="0 0 64 64" fill="none">
              <circle cx="32" cy="32" r="28" fill="#FFF1E6" />
              <path
                d="M20 24h24l-2.4 14.4a3 3 0 0 1-3 2.6H25.4a3 3 0 0 1-3-2.6L20 24Z"
                stroke="#FC641D"
                strokeWidth="2.4"
                strokeLinejoin="round"
              />
              <path
                d="M26 24v-3a6 6 0 0 1 12 0v3"
                stroke="#FC641D"
                strokeWidth="2.4"
                strokeLinecap="round"
              />
            </svg>
            <p>Add an eligible dish from any menu to start your order.</p>
          </div>
        ) : (
          <>
            <div className="cart-items-list">
              {cart?.items.map((item: Dish) => (
                <div className="cart-item-row" key={item.id}>
                  <img
                    src={HERO_FOOD_IMAGE}
                    alt={item.name}
                    className="cart-item-thumb"
                    onError={handleImageError}
                  />
                  <div className="cart-item-info">
                    <span className="cart-item-name">{item.name}</span>
                    <span className="cart-item-qty">Qty {item.quantity || 1}</span>
                  </div>
                  <strong className="cart-item-price">
                    {rupees(item.line_total ?? item.price)}
                  </strong>
                </div>
              ))}
            </div>

            <div className="cart-summary">
              <div className="cart-total-row">
                <span>Order total</span>
                <strong>{rupees(cart?.total)}</strong>
              </div>
              <p className="cart-note">
                Nothing is charged until you review &amp; confirm the order preview.
              </p>
            </div>
          </>
        )}

        <button
          type="button"
          className="btn-primary btn-full"
          disabled={!itemCount || busy}
          onClick={onReviewOrder}
        >
          Review &amp; checkout
        </button>
      </section>

      {order && (
        <section className="order-tracking-card">
          <div className="tracking-header">
            <span className="cart-eyebrow">Live Order</span>
            <span className="tracking-status-pill">{String(order.status)}</span>
          </div>
          <p className="tracking-total">{rupees(order.total)}</p>

          <div className="tracking-steps">
            <div className="tracking-step active">
              <span className="step-dot" />
              <span>Placed</span>
            </div>
            <div
              className={`tracking-step ${
                ["ACCEPTED", "PREPARING", "DELIVERED"].includes(String(order.status))
                  ? "active"
                  : ""
              }`}
            >
              <span className="step-dot" />
              <span>Confirmed</span>
            </div>
            <div
              className={`tracking-step ${
                String(order.status) === "DELIVERED" ? "active" : ""
              }`}
            >
              <span className="step-dot" />
              <span>Delivered</span>
            </div>
          </div>

          {["PLACED", "ACCEPTED"].includes(String(order.status)) && (
            <button
              type="button"
              className="btn-cancel-order"
              onClick={onCancelOrder}
            >
              Cancel order
            </button>
          )}
        </section>
      )}
    </aside>
  );
}
