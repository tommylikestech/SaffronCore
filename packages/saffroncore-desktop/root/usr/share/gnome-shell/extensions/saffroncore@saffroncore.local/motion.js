import Clutter from 'gi://Clutter';
import St from 'gi://St';

// Keep motion on the compositor's timeline and honor GNOME accessibility.
export function animateIn(actor, {x = 0, y = 8, duration = 180} = {}) {
    actor.remove_all_transitions();
    if (!St.Settings.get().enable_animations) {
        actor.opacity = 255;
        actor.translation_x = actor.translation_y = 0;
        return;
    }
    actor.opacity = 0;
    actor.translation_x = x;
    actor.translation_y = y;
    actor.ease({opacity: 255, translation_x: 0, translation_y: 0,
        duration, mode: Clutter.AnimationMode.EASE_OUT_CUBIC});
}

export class RevealMotion {
    constructor(actor, {scaleX = 1, scaleY = 1} = {}) {
        this.actor = actor;
        this.scaleX = scaleX;
        this.scaleY = scaleY;
        this.visible = false;
        this.actor.hide();
    }

    setVisible(visible, immediate = false) {
        if (this.visible === visible && !immediate) return;
        this.visible = visible;
        const actor = this.actor;
        actor.remove_all_transitions();
        if (immediate || !St.Settings.get().enable_animations) {
            actor.opacity = 255;
            actor.translation_y = 0;
            actor.scale_x = actor.scale_y = 1;
            actor.visible = visible;
            return;
        }
        if (visible) {
            if (!actor.visible) {
                actor.opacity = 0;
                actor.translation_y = -8;
                actor.scale_x = this.scaleX;
                actor.scale_y = this.scaleY;
            }
            actor.show();
            actor.ease({opacity: 255, translation_y: 0, scale_x: 1, scale_y: 1, duration: 180,
                mode: Clutter.AnimationMode.EASE_OUT_CUBIC});
        } else {
            actor.ease({opacity: 0, translation_y: -6, scale_x: this.scaleX, scale_y: this.scaleY, duration: 140,
                mode: Clutter.AnimationMode.EASE_OUT_QUAD,
                onComplete: () => { if (!this.visible) actor.hide(); }});
        }
    }

    destroy() {
        this.actor.remove_all_transitions();
        this.actor = null;
    }
}
