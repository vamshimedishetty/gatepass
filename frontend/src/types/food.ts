export interface Meal {
  id: number; name: string; starts_at: string; ends_at: string;
  starts_at_ist: string; ends_at_ist: string;
  only_entered: boolean; is_active: boolean;
  status: 'upcoming' | 'open' | 'closed' | 'inactive';
  redeemed_count: number; eligible_count: number; remaining_count: number;
}
export interface MealSlot {
  meal_id: number; name: string; status: string;
  redeemed: boolean; redeemed_at_ist: string | null;
}
export interface RedeemResult {
  status: 'redeemed' | 'already_redeemed' | 'no_session' | 'not_eligible' | 'invalid';
  message: string;
  meal_id: number | null; meal_name: string | null;
  participant_id: number | null; participant_name: string | null;
  is_leader: boolean;
  team_id: number | null; team_name: string | null;
  registration_id: string | null; college: string | null;
  redeemed_at_ist: string | null; volunteer_name: string | null;
  is_override: boolean;
  meals: MealSlot[]; remaining_meals: string[];
}
export interface FoodStats {
  meals: Meal[]; total_redeemed: number; open_meal: string | null;
  food_passes_generated: number; total_participants: number;
}
