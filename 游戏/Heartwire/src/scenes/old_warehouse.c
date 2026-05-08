/**
 * 旧仓库场景
 */

#include "scenes.h"
#include <stdlib.h>
#include <string.h>

static void old_warehouse_init(Scene* scene) {
    scene->data = calloc(1, sizeof(OldWarehouseData));
}

static void old_warehouse_update(Scene* scene, float dt) {
    // TODO: 实现
}

static void old_warehouse_render(Scene* scene) {
    SDL_SetRenderDrawColor(g_engine->renderer, 15, 15, 25, 255);
    SDL_RenderClear(g_engine->renderer);
    
    Color hint = {100, 100, 120, 180};
    render_text("旧仓库 - 待实现", (Vec2){WINDOW_WIDTH/2 - 60, WINDOW_HEIGHT/2}, hint, 16);
}

static void old_warehouse_handle_event(Scene* scene, SDL_Event* event) {
    if (event->type == SDL_EVENT_KEY_DOWN && event->key.key == SDLK_ESCAPE) {
        scenes_transition_to(SCENE_MAIN_MENU);
    }
}

static void old_warehouse_cleanup(Scene* scene) {
    if (scene->data) free(scene->data);
}

Scene* scene_old_warehouse_create(void) {
    Scene* scene = calloc(1, sizeof(Scene));
    strcpy(scene->name, "old_warehouse");
    scene->init = old_warehouse_init;
    scene->update = old_warehouse_update;
    scene->render = old_warehouse_render;
    scene->handle_event = old_warehouse_handle_event;
    scene->cleanup = old_warehouse_cleanup;
    return scene;
}
