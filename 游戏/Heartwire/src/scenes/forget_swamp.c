/**
 * 遗忘沼泽场景
 */

#include "scenes.h"
#include <stdlib.h>

static void forget_swamp_init(Scene* scene) {
    scene->data = calloc(1, sizeof(ForgetSwampData));
}

static void forget_swamp_update(Scene* scene, float dt) {}

static void forget_swamp_render(Scene* scene) {
    SDL_SetRenderDrawColor(g_engine->renderer, 10, 20, 15, 255);
    SDL_RenderClear(g_engine->renderer);
    render_text("遗忘沼泽 - 待实现", (Vec2){WINDOW_WIDTH/2 - 60, WINDOW_HEIGHT/2}, 
        (Color){100, 100, 120, 180}, 16);
}

static void forget_swamp_handle_event(Scene* scene, SDL_Event* event) {
    if (event->type == SDL_EVENT_KEY_DOWN && event->key.key == SDLK_ESCAPE) {
        scenes_transition_to(SCENE_MAIN_MENU);
    }
}

static void forget_swamp_cleanup(Scene* scene) { if (scene->data) free(scene->data); }

Scene* scene_forget_swamp_create(void) {
    Scene* s = calloc(1, sizeof(Scene));
    strcpy(s->name, "forget_swamp");
    s->init = forget_swamp_init;
    s->update = forget_swamp_update;
    s->render = forget_swamp_render;
    s->handle_event = forget_swamp_handle_event;
    s->cleanup = forget_swamp_cleanup;
    return s;
}
