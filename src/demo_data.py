"""Demo data for Streamlit dashboard - Completely isolated and deterministic.

This module generates SYNTHETIC DATA with fixed seed.
It has ZERO dependency on real indicators or external data.
Suitable for public demo without requiring Instacart dataset.
"""

from datetime import datetime, timedelta
from random import Random


class DeterministicDemoGenerator:
    """Generates reproducible synthetic demo data with fixed configuration."""
    
    # FIXED CONFIGURATION - never changes
    SEED = 42
    NUM_USERS = 60
    NUM_PRODUCTS = 20
    NUM_ORDERS = 500
    
    def __init__(self):
        """Initialize with fixed seed."""
        self.rng = Random(self.SEED)
        self.base_time = datetime(2024, 1, 1)
    
    def generate_users(self) -> list[dict]:
        """Generate synthetic users."""
        users = []
        for user_id in range(1, self.NUM_USERS + 1):
            users.append({
                "user_id": user_id,
                "user_num": user_id,
                "created_at": self.base_time - timedelta(days=self.rng.randint(30, 365)),
            })
        return users
    
    def generate_products(self) -> list[dict]:
        """Generate synthetic products."""
        products = []
        for product_id in range(1, self.NUM_PRODUCTS + 1):
            products.append({
                "product_id": product_id,
                "product_name": f"Product {product_id:03d}",
                "aisle_id": self.rng.randint(1, 20),
                "department_id": self.rng.randint(1, 10),
            })
        return products
    
    def generate_orders(self, users: list[dict]) -> list[dict]:
        """Generate synthetic orders with valid references."""
        orders = []
        
        for order_id in range(1, self.NUM_ORDERS + 1):
            user_id = self.rng.choice([u["user_id"] for u in users])
            
            # Distribute eval_sets realistically:
            # prior: ~98% (history), train: ~1.5% (training), test: ~0.5% (testing)
            if order_id <= int(self.NUM_ORDERS * 0.98):
                eval_set = "prior"
            elif order_id <= int(self.NUM_ORDERS * 0.995):
                eval_set = "train"
            else:
                eval_set = "test"
            
            # test set typically has no items available (future data)
            if eval_set == "test":
                items_available = False
                item_count = 0
            else:
                items_available = True
                item_count = self.rng.randint(5, 50)
            
            orders.append({
                "order_id": order_id,
                "user_id": user_id,
                "eval_set": eval_set,
                "order_number": self.rng.randint(1, 100),
                "order_dow": self.rng.randint(0, 6),
                "order_hour_of_day": self.rng.randint(0, 23),
                "days_since_prior_order": self.rng.randint(0, 30) if self.rng.random() > 0.3 else None,
                "item_count": item_count,
                "items_available": items_available,
            })
        
        return orders
    
    def generate_order_items(self, orders: list[dict], products: list[dict]) -> list[dict]:
        """Generate synthetic order items with integrity constraints."""
        items = []
        product_ids = [p["product_id"] for p in products]
        
        for order in orders:
            if not order["items_available"] or order["item_count"] == 0:
                # Test set has no items
                continue
            
            num_items = order["item_count"]
            for position in range(1, num_items + 1):
                # Reorder rate: ~40% chance
                reordered = 1 if self.rng.random() < 0.4 else 0
                
                items.append({
                    "order_id": order["order_id"],
                    "product_id": self.rng.choice(product_ids),
                    "add_to_cart_order": position,
                    "reordered": reordered,
                })
        
        return items
    
    def calculate_aggregates(
        self,
        orders: list[dict],
        items: list[dict],
        users: list[dict],
        products: list[dict]
    ) -> dict:
        """Calculate aggregates from synthetic data (not from external sources)."""
        
        # Filter to available orders
        available_orders = [o for o in orders if o["items_available"]]
        
        total_orders = len(available_orders)
        total_items = len(items)
        total_users = len(set(o["user_id"] for o in available_orders))
        total_products = len(set(i["product_id"] for i in items))
        
        reordered_items = sum(1 for i in items if i.get("reordered"))
        
        # Calculate metrics from actual data
        # Return as FRACTIONS (0-1 range), not as percentages
        reorder_rate = (reordered_items / total_items) if total_items > 0 else 0.0
        avg_items_per_order = total_items / total_orders if total_orders > 0 else 0.0
        repurchase_rate = 1.0  # Placeholder - would require complex user analysis
        
        return {
            "total_orders": total_orders,
            "total_items": total_items,
            "total_users": total_users,
            "total_products": total_products,
            "reordered_items": reordered_items,
            "reorder_rate": reorder_rate,
            "avg_items_per_order": avg_items_per_order,
            "repurchase_rate": repurchase_rate,
            "_source": "DEMO_SYNTHETIC_DETERMINISTIC",
            "_note": "Synthetic demo data generated with fixed seed=42. No dependency on real indicators.",
        }
    
    def generate_all(self) -> dict:
        """Generate complete demo dataset."""
        users = self.generate_users()
        products = self.generate_products()
        orders = self.generate_orders(users)
        items = self.generate_order_items(orders, products)
        
        # Calculate aggregates from synthetic data
        summary = self.calculate_aggregates(orders, items, users, products)
        
        # Eval set distribution from actual synthetic data
        from collections import Counter
        eval_counts = Counter(o["eval_set"] for o in orders if o["items_available"])
        orders_by_eval_set = [{"eval_set": k, "count": v} for k, v in sorted(eval_counts.items())]
        
        # Products snapshot
        product_counts = Counter(i["product_id"] for i in items)
        products_snapshot = [
            {**p, "total_orders": product_counts.get(p["product_id"], 0)}
            for p in products
        ]
        
        # Users summary
        users_summary = [
            {
                "user_id": u["user_id"],
                "total_orders": sum(1 for o in orders if o["user_id"] == u["user_id"] and o["items_available"]),
            }
            for u in users
        ]
        
        return {
            "gold_summary": summary,
            "orders_by_eval_set": orders_by_eval_set,
            "products_snapshot": products_snapshot,
            "orders_snapshot": orders,
            "users_summary": users_summary,
            "_source": "DEMO_SYNTHETIC_DETERMINISTIC",
        }


def generate_demo_aggregates() -> dict:
    """Generate pre-computed demo aggregates.
    
    ALWAYS generates synthetic data with fixed seed.
    Has ZERO dependency on real indicators or Instacart dataset.
    Safe for public demo environments.
    """
    generator = DeterministicDemoGenerator()
    return generator.generate_all()
