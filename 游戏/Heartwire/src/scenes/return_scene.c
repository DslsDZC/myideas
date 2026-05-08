/**
 * 回归场景
 */

#include "scenes.h"
#include <stdlib.h>

static void return_scene_init(Scene* scene) {
    scene->data = calloc(1, sizeof(ReturnData));
}

static void return_scene_update(Scene* scene, float dt) {}

static void return_scene_render(Scene* scene) {
    SDL_SetRenderDrawColor(g_engine->renderer, 10, 15, 25, 255);
    SDL_RenderClear(g_engine->renderer);
    render_text("回归 - 待实现", (Vec2){WINDOW_WIDTH/2 - 40, WINDOW_HEIGHT/2}, 
        (Color){100, 100, 120, 180}, 16);
}

static void return_scene_handle_event(Scene* scene, SDL_Event* event) {
    if (event->type == SDL_EVENT_KEY_DOWN && event->key.key == SDLK_ESCAPE) {
        scenes_transition_to(SCENE_MAIN_MENU);
    }
}

static void return_scene_cleanup(Scene* scene) { if (scene->data) free(scene->data); }

Scene* scene_return_create(void) {
    Scene* s = calloc(1, sizeof(Scene));
    strcpy(s->name, "return");
    s->init = return_scene_init;
    s->update = return_scene_update;
    s->render = return_scene_render;
    s->handle_event = return_scene_handle_event;
    s->cleanup = return_scene_cleanup;
    return s;
}
