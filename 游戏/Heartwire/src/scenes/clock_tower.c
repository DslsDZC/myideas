/**
 * 时钟塔场景
 */

#include "scenes.h"
#include <stdlib.h>

static void clock_tower_init(Scene* scene) {
    scene->data = calloc(1, sizeof(ClockTowerData));
}

static void clock_tower_update(Scene* scene, float dt) {}

static void clock_tower_render(Scene* scene) {
    SDL_SetRenderDrawColor(g_engine->renderer, 20, 15, 25, 255);
    SDL_RenderClear(g_engine->renderer);
    render_text("时钟塔 - 待实现", (Vec2){WINDOW_WIDTH/2 - 60, WINDOW_HEIGHT/2}, 
        (Color){100, 100, 120, 180}, 16);
}

static void clock_tower_handle_event(Scene* scene, SDL_Event* event) {
    if (event->type == SDL_EVENT_KEY_DOWN && event->key.key == SDLK_ESCAPE) {
        scenes_transition_to(SCENE_MAIN_MENU);
    }
}

static void clock_tower_cleanup(Scene* scene) { if (scene->data) free(scene->data); }

Scene* scene_clock_tower_create(void) {
    Scene* s = calloc(1, sizeof(Scene));
    strcpy(s->name, "clock_tower");
    s->init = clock_tower_init;
    s->update = clock_tower_update;
    s->render = clock_tower_render;
    s->handle_event = clock_tower_handle_event;
    s->cleanup = clock_tower_cleanup;
    return s;
}
