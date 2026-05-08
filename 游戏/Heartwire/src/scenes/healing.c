/**
 * 理心场景
 */

#include "scenes.h"
#include <stdlib.h>

static void healing_init(Scene* scene) {
    scene->data = calloc(1, sizeof(HealingData));
}

static void healing_update(Scene* scene, float dt) {}

static void healing_render(Scene* scene) {
    SDL_SetRenderDrawColor(g_engine->renderer, 15, 10, 20, 255);
    SDL_RenderClear(g_engine->renderer);
    render_text("理心 - 待实现", (Vec2){WINDOW_WIDTH/2 - 40, WINDOW_HEIGHT/2}, 
        (Color){100, 100, 120, 180}, 16);
}

static void healing_handle_event(Scene* scene, SDL_Event* event) {
    if (event->type == SDL_EVENT_KEY_DOWN && event->key.key == SDLK_ESCAPE) {
        scenes_transition_to(SCENE_MAIN_MENU);
    }
}

static void healing_cleanup(Scene* scene) { if (scene->data) free(scene->data); }

Scene* scene_healing_create(void) {
    Scene* s = calloc(1, sizeof(Scene));
    strcpy(s->name, "healing");
    s->init = healing_init;
    s->update = healing_update;
    s->render = healing_render;
    s->handle_event = healing_handle_event;
    s->cleanup = healing_cleanup;
    return s;
}
